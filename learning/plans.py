"""Curriculum revisions, exact approvals and unit versions."""
from copy import deepcopy
from datetime import timedelta

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import AgentApproval, LearningPlan, PlanRevision, PlanUnit, UnitVersion
from .protocol import ProtocolError, UNIT_OUTLINE, curriculum_content, digest, require

APPROVAL_DAYS = 7
QUIZ_DROPPED = {
    'ru': 'Один или несколько вопросов теста убраны: их ответ не подтверждён текстом занятия.',
    'kk': 'Тесттің бір немесе бірнеше сұрағы алынып тасталды: жауабы сабақ мәтінімен расталмаған.',
    'en': 'One or more quiz questions were removed: the lesson text does not prove their answers.'}
NO_SOURCES = {
    'ru': 'Внешние источники не использованы: проверьте факты самостоятельно.',
    'kk': 'Сыртқы дереккөздер пайдаланылмады: деректерді өзіңіз тексеріңіз.',
    'en': 'No external sources were used: verify the facts yourself.',
}


class PlanConflict(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def writer():
    LearningPlan.objects.filter(pk__isnull=True).update(error='')  # Take the SQLite writer slot before reads.


def request_approval(plan, action, content_hash):
    approval, _ = AgentApproval.objects.update_or_create(plan=plan, action=action, content_hash=content_hash, defaults={
        'owner_id': plan.owner_id, 'used_at': None, 'expires_at': timezone.now() + timedelta(days=APPROVAL_DAYS)})
    return approval


def propose(plan, content, *, origin, run=None, catalog=None, reason=''):
    """Store an immutable proposal. The confirmed curriculum does not change until approval."""
    previous = plan.revisions.first()
    PlanRevision.objects.filter(plan=plan, state='proposed').update(state='superseded')
    revision = PlanRevision.objects.create(
        plan=plan, number=(previous.number if previous else 0) + 1, origin=origin, reason=reason, content=content,
        content_hash=digest(content), run=run, catalog=catalog if catalog is not None else previous.catalog if previous else [])
    request_approval(plan, 'confirm_plan', revision.content_hash)
    if plan.status != 'active':
        plan.status = 'proposed'
        plan.title = content['title'][:200]
    plan.error = plan.message = ''
    plan.save(update_fields=['status', 'title', 'error', 'message', 'updated_at'])
    return revision


def to_curriculum_submission(content):
    data = {k: content[k] for k in ('title', 'description', 'objectives', 'questions', 'warnings')}
    data['units'] = [{k: v for k, v in unit.items() if k != 'key'} for unit in content['units']]
    return data


def edit(plan, base_number, submission, keys):
    """The owner edits the latest revision; source references can be removed but not invented."""
    with transaction.atomic():
        writer()
        plan.refresh_from_db()
        latest = plan.revisions.first()
        if latest is None or plan.status not in ('proposed', 'active') or latest.number != base_number:
            raise PlanConflict('revision_changed')
        existing = {u['key'] for r in plan.revisions.all() for u in r.content['units']}
        chosen = [k for k in keys if k]
        if len(set(chosen)) != len(chosen) or not set(chosen) <= existing or len(keys) != len(submission.get('units', [])):
            raise ProtocolError('schema_invalid', ['$.units: invalid unit keys'])
        known = {s for u in latest.content['units'] for s in u['source_ids']}
        # Keys of removed units stay reserved so a new unit never inherits their content or attempts.
        content = curriculum_content(submission, keys=_allocate(keys, existing), known_sources=known)
        return propose(plan, content, origin='edit')


def _allocate(keys, reserved):
    numbers = [int(k[1:]) for k in reserved]
    following = max(numbers, default=0)
    result = []
    for key in keys:
        if not key:
            following += 1
            key = f'u{following:02d}'
        result.append(key)
    return result


def with_inserted_unit(content, after_key, unit, *, known):
    require(UNIT_OUTLINE, unit)
    submission = to_curriculum_submission(deepcopy(content))
    keys = [u['key'] for u in content['units']]
    index = keys.index(after_key) + 1 if after_key in keys else len(keys)
    module = content['units'][index - 1]['module'] if index else ''
    submission['units'].insert(index, {**unit, 'module': unit.get('module') or module})
    sources = known | {s for u in content['units'] for s in u['source_ids']}
    return curriculum_content(submission, keys=_allocate([*keys[:index], None, *keys[index:]], set(keys)), known_sources=sources)


def consume_approval(plan, action, content_hash):
    """Return True when newly consumed, False when this exact approval was already used."""
    approval = AgentApproval.objects.filter(plan=plan, owner_id=plan.owner_id, action=action, content_hash=content_hash).first()
    if approval is None:
        raise PlanConflict('approval_mismatch')
    if approval.used_at:
        return False
    if approval.expires_at <= timezone.now():
        raise PlanConflict('approval_expired')
    approval.used_at = timezone.now()
    approval.save(update_fields=['used_at'])
    return True


def confirm(plan, number, content_hash):
    """Apply exactly the reviewed revision. A repeated confirmation is a no-op."""
    with transaction.atomic():
        writer()
        plan.refresh_from_db()
        revision = plan.revisions.filter(number=number, content_hash=content_hash).first()
        if revision is None:
            raise PlanConflict('approval_mismatch')
        if plan.revision_id == revision.pk:
            return False
        if revision.state != 'proposed' or plan.revisions.first().pk != revision.pk or plan.status not in ('proposed', 'active'):
            raise PlanConflict('revision_changed')
        if not consume_approval(plan, 'confirm_plan', content_hash):
            raise PlanConflict('approval_mismatch')
        PlanRevision.objects.filter(plan=plan, state='confirmed').update(state='superseded')
        revision.state = 'confirmed'
        revision.save(update_fields=['state'])
        keys = [u['key'] for u in revision.content['units']]
        plan.units.exclude(key__in=keys).update(active=False)
        for order, outline in enumerate(revision.content['units'], 1):
            PlanUnit.objects.update_or_create(plan=plan, key=outline['key'],
                                              defaults={'order': order, 'outline': outline, 'active': True})
        plan.revision, plan.status, plan.title = revision, 'active', revision.content['title'][:200]
        plan.save(update_fields=['revision', 'status', 'title', 'updated_at'])
        return True


def decline(plan, number):
    with transaction.atomic():
        writer()
        changed = PlanRevision.objects.filter(plan=plan, number=number, state='proposed').update(state='declined')
        if not changed or not plan.revision_id:
            raise PlanConflict('revision_changed')


def save_unit(unit, content, grading, *, origin, run=None):
    number = (unit.versions.aggregate(v=Max('number'))['v'] or 0) + 1
    version = UnitVersion.objects.create(unit=unit, number=number, origin=origin, content=content, grading=grading,
                                         content_hash=digest([content, grading]), run=run)
    PlanUnit.objects.filter(pk=unit.pk).update(current=version, status='ready', error='')
    LearningPlan.objects.filter(pk=unit.plan_id).update(updated_at=timezone.now())
    return version
