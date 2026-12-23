"""Closed read-only LMS registry. Actor always comes from server context."""
from dataclasses import dataclass
import json

from .feasibility import ProofError, definition
from .lexical import query_terms, score
from .providers.deadline import request_deadline


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    properties: dict
    profiles: tuple
    permission: str
    timeout: int = 2
    retries: int = 0
    read_only: bool = True
    requires_approval: bool = False
    tracing: str = 'name-and-count-only'

    def definition(self):
        return definition(self.name, self.description, self.properties, list(self.properties))


PROFILES = {
    'architect': 'Help plan study using permitted catalog context. Do not create or publish courses.',
    'tutor': 'Explain permitted learning materials. Never grade, reveal answer keys, or change progress.',
}
TOOLS = (
    Tool('search_published_courses', 'Search public course titles; returns course IDs.',
         {'query': {'type': 'string', 'minLength': 1, 'maxLength': 80}},
         ('architect', 'tutor'), 'active authenticated user'),
    Tool('read_authorized_lesson_excerpt', 'Read a permitted lesson excerpt by lesson ID.',
         {'lesson_id': {'type': 'integer', 'minimum': 1}},
         ('tutor',), 'courses.permissions.can_access_lesson'),
    Tool('get_my_learning_context', 'List your enrolled course IDs, titles and permitted lesson IDs.',
         {}, ('architect', 'tutor'), 'current actor enrollment only'),
)
REGISTRY = {tool.name: tool for tool in TOOLS}


def authorize(actor, profile):
    if getattr(actor, 'pk', None):
        actor.refresh_from_db(fields=['is_active','role'])
    if not actor.is_authenticated or not actor.is_active or profile not in PROFILES:
        raise ProofError('agent_access_denied')


def rank_courses(query):
    """Published catalog only. SQLite icontains is case-sensitive for Cyrillic, so rank in Python."""
    from courses.models import Course
    terms = query_terms(query)
    # Three quarters of the meaningful query must match, not any shared common word.
    needed = max(1, len(terms) - 1) if len(terms) > 1 else 1
    ranked = []
    for row in Course.objects.filter(is_published=True).order_by('pk').values('id', 'title', 'slug', 'level', 'description')[:500]:
        text = f"{row['title']} {row['description']}"
        if sum(score([s], text) > 0 for s in terms) >= needed and terms:
            ranked.append((score(terms, row['title'], row['description']), row))
    ranked.sort(key=lambda item: (-item[0], item[1]['id']))
    return [row for _, row in ranked]


def execute(actor, profile, name, arguments):
    from courses.models import Lesson
    from courses.permissions import can_access_lesson
    from progress.models import Enrollment
    authorize(actor, profile)
    tool = REGISTRY.get(name)
    if tool is None or profile not in tool.profiles:
        raise ProofError('tool_denied')
    if type(arguments) is not dict or set(arguments) != set(tool.properties):
        raise ProofError('tool_arguments')
    for key, schema in tool.properties.items():
        value = arguments[key]
        if schema['type'] == 'integer':
            if type(value) is not int or not 1 <= value <= 2147483647:
                raise ProofError('tool_arguments')
        elif type(value) is not str or not value.strip() or len(value) > schema['maxLength']:
            raise ProofError('tool_arguments')
    with request_deadline(tool.timeout):
        if name == 'search_published_courses':
            result = [{'id': row['id'], 'title': row['title']} for row in rank_courses(arguments['query'])[:5]]
        elif name == 'read_authorized_lesson_excerpt':
            lesson = Lesson.objects.select_related('module__course').filter(pk=arguments['lesson_id']).first()
            if lesson is None or not can_access_lesson(actor, lesson):
                raise ProofError('tool_denied')
            result = {'lesson_id': lesson.pk, 'title': lesson.title[:200], 'excerpt': lesson.text_content[:1600]}
        else:
            enrollments = Enrollment.objects.filter(student=actor).order_by('pk').select_related('course')[:3]
            result = [{'course_id': e.course_id, 'title': e.course.title[:200],
                       'lesson_ids': list(Lesson.objects.filter(module__course=e.course)
                                          .order_by('module__order', 'order', 'pk').values_list('pk', flat=True)[:16])}
                      for e in enrollments]
    encoded = json.dumps(result, ensure_ascii=False, allow_nan=False)
    if len(encoded.encode()) > 4000 or not isinstance(result, (dict, list)):
        raise ProofError('tool_result_limit')
    return result
