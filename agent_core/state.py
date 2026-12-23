"""Short SQLite write transactions; compare-and-swap lease fencing."""
from contextlib import contextmanager
from datetime import timedelta
import uuid
from django.db import transaction
from django.utils import timezone
from .models import AgentEvent, AgentRun
from .feasibility import ProofError
from .policy import MAX_EVENTS, POLICIES, TOOL_NAMES

TERMINAL = {'succeeded', 'failed', 'cancelled'}
KINDS = {'run.queued','run.started','model.requested','model.completed','tool.started',
         'tool.completed','run.completed','run.failed','run.cancel_requested','run.cancelled',
         'tool.rejected','model.waiting','model.retried','artifact.saved','approval.requested'}
# Safe validation codes only, never argument values or provider text.
CODES = {'catalog_required','research_required','sources_unknown','schema_invalid','quality_low',
         'answer_key_unverified','not_found','not_available','limit_reached','answer_revealed','no_results','duplicate_call'}


def finished_locked(run):
    """Settle the domain object of a terminal run inside the same transaction."""
    if run.task != 'chat':
        from learning.jobs import on_finished
        on_finished(run)


def event_locked(run, kind, data=None):
    if kind not in KINDS or run.sequence >= MAX_EVENTS:
        raise ProofError('event_limit')
    data = data or {}
    if set(data) - {'tool','items','input_tokens','output_tokens','code'}:
        raise ProofError('event_invalid')
    if ('tool' in data and data['tool'] not in TOOL_NAMES) or ('code' in data and data['code'] not in CODES):
        raise ProofError('event_invalid')
    if any(type(v) is not int or not 0 <= v <= 131072 for k,v in data.items() if k not in ('tool','code')):
        raise ProofError('event_invalid')
    run.sequence += 1
    run.save(update_fields=['sequence','updated_at'])
    AgentEvent.objects.create(run=run, sequence=run.sequence, kind=kind, data=data)


def _interrupt_locked(run):
    run.status='failed';run.error='worker_interrupted'
    run.lease=None;run.lease_until=None;run.save()
    event_locked(run,'run.failed')
    finished_locked(run)


def recover():
    """Settle runs left by a stopped worker. The caller holds the exclusive worker lock,

    so no live process can own a 'running' row. External inference is never repeated."""
    with transaction.atomic():
        AgentRun.objects.filter(pk__isnull=True).update(sequence=0)
        rows = list(AgentRun.objects.filter(status='running'))
        for row in rows:
            _interrupt_locked(row)
        return len(rows)


def claim():
    # Caller owns process-level flock. Force a write before reads to reserve SQLite
    # writer slot, rather than assuming select_for_update works on SQLite.
    with transaction.atomic():
        AgentRun.objects.filter(pk__isnull=True).update(sequence=0)
        for stale in AgentRun.objects.filter(status='running',lease_until__lt=timezone.now()):
            _interrupt_locked(stale)
        row = AgentRun.objects.filter(status='queued').order_by('created_at','pk').first()
        if row is None:
            return None
        token = uuid.uuid4()
        lease = POLICIES[row.task].lease_seconds if row.task in POLICIES else 90
        changed = AgentRun.objects.filter(pk=row.pk,status='queued').update(
            status='running',lease=token,lease_until=timezone.now()+timedelta(seconds=lease))
        if not changed:
            return None
        row.refresh_from_db();event_locked(row,'run.started')
        return row


@contextmanager
def fenced(run_id, token):
    """Write transaction owned by the current lease; late or cancelled workers never write."""
    with transaction.atomic():
        changed = AgentRun.objects.filter(pk=run_id,status='running',lease=token,lease_until__gt=timezone.now()).update(updated_at=timezone.now())
        if not changed:
            raise ProofError('lease_lost')
        row = AgentRun.objects.get(pk=run_id)
        if row.cancel_requested:
            raise ProofError('run_cancelled')
        yield row


def emit(run_id, token, kind, data):
    with fenced(run_id, token) as row:
        event_locked(row,kind,data)


def finish(run_id, token, *, result='', error=''):
    with transaction.atomic():
        changed = AgentRun.objects.filter(pk=run_id,status='running',lease=token,lease_until__gt=timezone.now()).update(updated_at=timezone.now())
        if not changed:
            raise ProofError('lease_lost')
        row = AgentRun.objects.get(pk=run_id)
        row.status = 'cancelled' if row.cancel_requested or error == 'run_cancelled' else 'failed' if error else 'succeeded'
        row.result = result if row.status == 'succeeded' else ''
        row.error = error;row.lease = None;row.lease_until = None
        row.save()
        event_locked(row,{'succeeded':'run.completed','failed':'run.failed','cancelled':'run.cancelled'}[row.status])
        finished_locked(row)
