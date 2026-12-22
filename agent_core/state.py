"""Short SQLite write transactions; compare-and-swap lease fencing."""
from datetime import timedelta
import uuid
from django.db import transaction
from django.utils import timezone
from .models import AgentEvent, AgentRun
from .feasibility import ProofError

TERMINAL = {'succeeded', 'failed', 'cancelled'}
KINDS = {'run.queued','run.started','model.requested','model.completed','tool.started',
         'tool.completed','run.completed','run.failed','run.cancel_requested','run.cancelled'}


def event_locked(run, kind, data=None):
    if kind not in KINDS or run.sequence >= 32:
        raise ProofError('event_limit')
    data = data or {}
    if set(data) - {'tool','items','input_tokens','output_tokens'}:
        raise ProofError('event_invalid')
    if 'tool' in data and data['tool'] not in {'unknown','search_published_courses',
           'read_authorized_lesson_excerpt','get_my_learning_context'}:
        raise ProofError('event_invalid')
    if any(type(v) is not int or not 0 <= v <= 131072 for k,v in data.items() if k != 'tool'):
        raise ProofError('event_invalid')
    run.sequence += 1
    run.save(update_fields=['sequence','updated_at'])
    AgentEvent.objects.create(run=run, sequence=run.sequence, kind=kind, data=data)


def claim():
    # Caller owns process-level flock. Force a write before reads to reserve SQLite
    # writer slot, rather than assuming select_for_update works on SQLite.
    with transaction.atomic():
        AgentRun.objects.filter(pk__isnull=True).update(sequence=0)
        for stale in AgentRun.objects.filter(status='running',lease_until__lt=timezone.now()):
            stale.status='failed';stale.error='worker_interrupted'
            stale.lease=None;stale.lease_until=None;stale.save()
            event_locked(stale,'run.failed')
        row = AgentRun.objects.filter(status='queued').order_by('created_at','pk').first()
        if row is None:
            return None
        token = uuid.uuid4()
        changed = AgentRun.objects.filter(pk=row.pk,status='queued').update(
            status='running',lease=token,lease_until=timezone.now()+timedelta(seconds=90))
        if not changed:
            return None
        row.refresh_from_db();event_locked(row,'run.started')
        return row


def emit(run_id, token, kind, data):
    with transaction.atomic():
        changed = AgentRun.objects.filter(pk=run_id,status='running',lease=token,lease_until__gt=timezone.now()).update(updated_at=timezone.now())
        if not changed:
            raise ProofError('lease_lost')
        row = AgentRun.objects.get(pk=run_id)
        if row.cancel_requested:
            raise ProofError('run_cancelled')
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
