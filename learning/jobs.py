"""Queueing bounded background work and settling plans/units when a run ends."""
import uuid

from django.db import transaction

from agent_core.models import AgentRun
from agent_core.service import ACTIVE, RunRefused, enqueue
from .models import LearningPlan, PlanUnit
from .plans import PlanConflict, writer

GOALS = {  # The model reads details through tools; the user goal stays in the brief.
    'path_plan': 'Prepare a personal learning curriculum for this request: ',
    'course_plan': 'Prepare a course outline for this request: ',
}


def start_plan(plan, key):
    """Queue curriculum research. Existing confirmed content stays untouched until approval."""
    task = 'path_plan' if plan.kind == 'personal' else 'course_plan'
    with transaction.atomic():
        run, created = enqueue(plan.owner, task=task, goal=GOALS[task] + plan.goal, key=key,
                               payload={'plan': str(plan.pk), 'goal': plan.goal, 'minutes': plan.minutes, 'level': plan.level})
        if created:
            LearningPlan.objects.filter(pk=plan.pk).update(run=run, status='planning', error='', message='')
    return run


def start_unit(unit, key):
    plan = unit.plan
    task = 'path_unit' if plan.kind == 'personal' else 'course_unit'
    with transaction.atomic():
        writer()
        unit.refresh_from_db()
        plan.refresh_from_db()
        existing = AgentRun.objects.filter(owner=plan.owner, idempotency_key=key).first()
        if existing is None and (plan.status != 'active' or not unit.active):
            raise PlanConflict('plan_not_confirmed')
        run, created = enqueue(plan.owner, task=task, goal=f"Prepare the lesson: {unit.outline['title']}", key=key,
                               payload={'plan': str(plan.pk), 'unit': unit.key})
        if created:
            PlanUnit.objects.filter(pk=unit.pk).update(run=run, status='generating', error='')
    return run


def next_unit(plan):
    return plan.units.filter(active=True, status__in=['not_ready', 'error']).order_by('order').first()


def start_all(plan):
    """Prepare the remaining lessons one bounded run at a time; finished lessons are skipped."""
    with transaction.atomic():
        writer()
        unit = next_unit(plan)
        if unit is None:
            raise PlanConflict('nothing_to_prepare')
        LearningPlan.objects.filter(pk=plan.pk).update(auto_prepare=True, error='')
        return start_unit(unit, uuid.uuid4())


def start_tutor(unit, key, *, attempt=None, message=''):
    if unit.current_id is None:
        raise PlanConflict('unit_not_ready')
    from .engine import session_for
    session_for(unit)
    goal = message.strip() or ('Help the student with this attempt.' if attempt else 'Suggest what the student should do next.')
    return enqueue(unit.plan.owner, task='tutor_help', goal=goal[:1000], key=key,
                   payload={'plan': str(unit.plan_id), 'unit': unit.key, **({'attempt': attempt.pk} if attempt else {})})


def trigger_tutor(attempt, streak_needed):
    """One automatic Tutor run per question and version, only with the learner's explicit setting."""
    from .engine import wrong_streak
    unit = attempt.session.unit
    if unit.plan.tutor_mode != 'auto' or attempt.is_correct is not False or wrong_streak(attempt) != streak_needed:
        return None
    # Deterministic key: replays and parallel requests resolve to the same paid run.
    key = uuid.uuid5(uuid.NAMESPACE_URL, f'tutor:{attempt.session_id}:{attempt.version_id}:{attempt.suggestion_id}:{attempt.block_id}')
    if AgentRun.objects.filter(owner=unit.plan.owner, idempotency_key=key).exists():
        return None
    try:
        return start_tutor(unit, key, attempt=attempt)[0]
    except RunRefused:
        return None  # Busy or out of quota: the learner can still ask manually.


def on_finished(run):
    """Called inside the transaction that makes the run terminal."""
    if run.task == 'tutor_help':
        return
    plan = LearningPlan.objects.filter(pk=run.payload.get('plan')).first()
    if plan is None:
        return
    if run.task.endswith('_plan'):
        if plan.run_id == run.pk and plan.status == 'planning':
            failed = run.error or ('run_cancelled' if run.status == 'cancelled' else 'no_curriculum')
            LearningPlan.objects.filter(pk=plan.pk).update(
                status='active' if plan.revision_id else 'failed', error=failed, message=run.result[:4000])
        return
    unit = PlanUnit.objects.filter(plan=plan, key=run.payload.get('unit'), run=run).first()
    if unit and unit.status == 'generating':
        failed = run.error or ('run_cancelled' if run.status == 'cancelled' else 'no_content')
        # A failed regeneration keeps the previous usable lesson.
        PlanUnit.objects.filter(pk=unit.pk).update(status='ready' if unit.current_id else 'error', error=failed)
        LearningPlan.objects.filter(pk=plan.pk).update(auto_prepare=False)
        return
    if run.status != 'succeeded':
        LearningPlan.objects.filter(pk=plan.pk).update(auto_prepare=False)
    elif plan.auto_prepare:
        following = next_unit(plan)
        code = ''
        if following:
            try:
                start_unit(following, uuid.uuid5(run.idempotency_key, following.key))
                return
            except (RunRefused, PlanConflict) as error:
                code = error.code
        LearningPlan.objects.filter(pk=plan.pk).update(auto_prepare=False, error=code)


def stop_all(plan):
    LearningPlan.objects.filter(pk=plan.pk).update(auto_prepare=False)


def active_run(owner):
    return AgentRun.objects.filter(owner=owner, status__in=ACTIVE).first()
