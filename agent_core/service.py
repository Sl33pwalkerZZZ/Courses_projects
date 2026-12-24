"""The only way to queue a run: idempotent, one active run per owner, hourly quotas."""
from datetime import timedelta
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from .access import allowed
from .models import AgentRun, AgentSession
from .policy import POLICIES, course_test_quotas_disabled
from .state import event_locked, finished_locked

ACTIVE = ('queued', 'running')


class RunRefused(Exception):
    def __init__(self, code, status):
        self.code, self.status = code, status
        super().__init__(code)


def hourly_limit(task):
    return 5 if task == 'chat' else getattr(settings, 'LEARNING_RUNS_PER_HOUR', 40)


def reserve_writer():
    # An empty UPDATE takes the SQLite writer slot before quota/idempotency reads.
    AgentRun.objects.filter(pk__isnull=True).update(sequence=0)


def enqueue(owner, *, task, goal, key, profile=None, payload=None):
    """Return (run, created). Raises RunRefused with a safe public code."""
    profile = profile or POLICIES[task].profile
    payload = payload or {}
    if not allowed(owner):  # Also stops a prepared queue after the role was withdrawn.
        raise RunRefused('agent_access_denied', 403)
    if task == 'chat' and getattr(settings, 'AGENT_BUDGET_PATH', None) is None:
        raise RunRefused('provider_off', 503)
    try:
        with transaction.atomic():
            reserve_writer()
            existing = AgentRun.objects.filter(owner=owner, idempotency_key=key).first()
            if existing:
                if (existing.profile, existing.goal, existing.task, existing.payload) != (profile, goal, task, payload):
                    raise RunRefused('idempotency_conflict', 409)
                return existing, False
            if AgentRun.objects.filter(owner=owner, status__in=ACTIVE).exists():
                raise RunRefused('run_active', 409)
            if task != 'chat' and getattr(settings, 'AGENT_PROVIDER_MODE', 'off') == 'off':
                raise RunRefused('provider_off', 503)  # Never queue work that nothing can execute.
            recent = AgentRun.objects.filter(owner=owner, created_at__gte=timezone.now() - timedelta(hours=1))
            recent = recent.filter(task='chat') if task == 'chat' else recent.exclude(task='chat')
            if not course_test_quotas_disabled(task) and recent.count() >= hourly_limit(task):
                raise RunRefused('run_quota', 429)
            session = AgentSession.objects.create(owner=owner)
            run = AgentRun.objects.create(session=session, owner=owner, idempotency_key=key,
                                          profile=profile, goal=goal, task=task, payload=payload)
            event_locked(run, 'run.queued')
            return run, True
    except IntegrityError:
        raise RunRefused('run_conflict', 409) from None


def cancel(owner, pk):
    with transaction.atomic():
        changed = AgentRun.objects.filter(pk=pk, owner=owner, status__in=ACTIVE,
                                          cancel_requested=False).update(cancel_requested=True)
        run = AgentRun.objects.get(pk=pk, owner=owner)
        if changed:
            event_locked(run, 'run.cancel_requested')
            if run.status == 'queued':
                run.status = 'cancelled'
                run.save(update_fields=['status', 'updated_at'])
                event_locked(run, 'run.cancelled')
                finished_locked(run)
    return run
