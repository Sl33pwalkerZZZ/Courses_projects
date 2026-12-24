"""Explicit allowlists for API responses. Grading specs appear only in the instructor view."""
from django.conf import settings

from . import engine
from .models import AgentApproval, RunSource, Source
from .protocol import media_of, to_submission


def source_data(source):
    return {'id': source.pk, 'title': source.title, 'url': source.url, 'kind': source.kind, 'language': source.language,
            'status': source.status, 'rights': source.rights, 'retrieved_at': source.retrieved_at.isoformat()}


def sources_for(ids):
    rows = {s.pk: s for s in Source.objects.filter(pk__in=ids)}
    return [source_data(rows[i]) for i in dict.fromkeys(ids) if i in rows]


def run_sources(run):
    return [{**source_data(row.source), 'was_read': row.was_read}
            for row in RunSource.objects.filter(run=run).select_related('source').order_by('-was_read', 'pk')[:40]]


def capabilities():
    from .web import configured_search
    return {'provider': getattr(settings, 'AGENT_PROVIDER_MODE', 'off'), 'web_search': configured_search() is not None,
            'vision': False, 'code_execution': False}


def revision_data(plan, revision):
    if revision is None:
        return None
    approval = AgentApproval.objects.filter(plan=plan, action='confirm_plan', content_hash=revision.content_hash).first()
    ids = [s for u in revision.content['units'] for s in u['source_ids']]
    return {'number': revision.number, 'state': revision.state, 'origin': revision.origin, 'reason': revision.reason,
            'content_hash': revision.content_hash, 'content': revision.content, 'catalog': revision.catalog,
            'sources': sources_for(ids), 'expires_at': approval.expires_at.isoformat() if approval and not approval.used_at else None}


def unit_summary(unit):
    state = engine.progress(unit)
    return {'key': unit.key, 'order': unit.order, 'outline': unit.outline, 'status': unit.status, 'error': unit.error,
            'run': str(unit.run_id) if unit.run_id and unit.status == 'generating' else None,
            'version': unit.current.number if unit.current_id else None,
            'origin': unit.current.origin if unit.current_id else None,
            'completed': state['completed'], 'required': state['required'], 'done': state['done']}


def plan_summary(plan):
    units = list(plan.units.filter(active=True).select_related('current', 'session'))
    done = sum(bool(getattr(u, 'session', None) and u.session.completed_at) for u in units)
    following = next((u for u in units if not (getattr(u, 'session', None) and u.session.completed_at)), None)
    return {'id': str(plan.pk), 'kind': plan.kind, 'title': plan.title or plan.goal, 'goal': plan.goal, 'language': plan.language,
            'level': plan.level, 'minutes': plan.minutes, 'status': plan.status, 'error': plan.error,
            'unit_count': len(units), 'ready_units': sum(u.current_id is not None for u in units), 'completed_units': done,
            'progress_percent': round(100 * done / len(units)) if units else 0,
            'next_unit': {'key': following.key, 'title': following.outline['title'], 'ready': following.current_id is not None}
            if following and plan.status == 'active' else None,
            'imported_course': plan.imported_course_id, 'updated_at': plan.updated_at.isoformat()}


def plan_data(plan):
    latest = plan.revisions.first()
    proposal = latest if latest and latest.state == 'proposed' else None
    return {**plan_summary(plan), 'brief': plan.brief, 'message': plan.message, 'tutor_mode': plan.tutor_mode,
            'auto_prepare': plan.auto_prepare,
            'run': str(plan.run_id) if plan.run_id and plan.run.status in ('queued', 'running') else None,
            'revision': revision_data(plan, plan.revision), 'proposal': revision_data(plan, proposal),
            'units': [unit_summary(u) for u in plan.units.filter(active=True).select_related('current')],
            'capabilities': capabilities()}


def suggestion_data(row):
    last = row.attempts.last()
    return {'id': row.pk, 'kind': row.kind, 'origin': row.origin, 'content': row.content, 'attempt': row.attempt_id,
            'sources': sources_for(row.content.get('sources', [])),
            'result': engine.feedback(last) if last else None, 'created_at': row.created_at.isoformat()}


def unit_data(unit):
    """Student view: public blocks only."""
    data = {**unit_summary(unit), 'plan': {'id': str(unit.plan_id), 'title': unit.plan.title, 'tutor_mode': unit.plan.tutor_mode},
            'units': [unit_summary(u) for u in unit.plan.units.filter(active=True).select_related('current')],
            'capabilities': capabilities(), 'content': None, 'sources': [], 'session': None}
    if unit.current_id is None:
        return data
    session = engine.session_for(unit)
    latest = {}
    for row in session.attempts.filter(version=unit.current).select_related('version', 'session'):
        latest[row.block_id] = row
    data.update(content=unit.current.content, sources=sources_for(unit.current.content['sources']), session={
        'position': session.position, 'completed_at': session.completed_at.isoformat() if session.completed_at else None,
        'done_blocks': engine.progress(unit)['done_blocks'],
        'attempts': {key: engine.feedback(row) for key, row in latest.items()},
        'attempt_count': session.attempts.count(),
        'suggestions': [suggestion_data(s) for s in session.suggestions.order_by('-pk')[:12]][::-1]})
    return data


def draft_unit_data(unit):
    """Instructor view of an own draft: editable submission including answer keys."""
    data = {**unit_summary(unit), 'content': None, 'sources': []}
    if unit.current_id:
        data.update(content=to_submission(unit.current.content, unit.current.grading), media=media_of(unit.current.content),
                    verification={b['id']: b['verification'] for b in unit.current.content['blocks'] if b['type'] == 'quiz'},
                    sources=sources_for(unit.current.content['sources']))
    return data
