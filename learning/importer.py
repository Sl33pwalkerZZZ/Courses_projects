"""Turn a reviewed course draft into an ordinary unpublished Studio course, once."""
from django.db import transaction

from courses.models import CourseImport, Module, Lesson
from studio.serializers import AssignmentWriteSerializer, CourseWriteSerializer, LessonWriteSerializer, QuizWriteSerializer
from studio.services import fingerprint
from studio.views import create_course, save_lesson, save_quiz, validated

from .models import LearningPlan, Source
from .plans import PlanConflict, consume_approval, request_approval, writer
from .protocol import digest, plain

VERSION = 'ai-draft-v1'
LABELS = {
    'ru': {'practice': 'Практика', 'example': 'Пример', 'sources': 'Источники', 'summary': 'Итог', 'quiz': 'Проверка знаний',
           'module': 'Программа курса', 'material': 'Материал', 'check': 'Ответьте на вопросы по материалу урока.'},
    'kk': {'practice': 'Практика', 'example': 'Мысал', 'sources': 'Дереккөздер', 'summary': 'Қорытынды', 'quiz': 'Білімді тексеру',
           'module': 'Курс бағдарламасы', 'material': 'Материал', 'check': 'Сабақ материалы бойынша сұрақтарға жауап беріңіз.'},
    'en': {'practice': 'Practice', 'example': 'Example', 'sources': 'Sources', 'summary': 'Summary', 'quiz': 'Knowledge check',
           'module': 'Course programme', 'material': 'Material', 'check': 'Answer the questions about the lesson.'},
}


def paragraph(value):
    """Studio separates paragraphs with a blank line, so one block must not contain one."""
    return '\n'.join(line for line in value.strip().split('\n') if line.strip())


def convert(unit, language):
    """Return Studio payloads for one lesson and codes of everything that changes form."""
    content, grading, labels = unit.current.content, unit.current.grading, LABELS[language]
    parts, sections, questions, assignments, notes = [], [], [], [], []

    def heading(title):
        title = plain(title)
        title, base, n = title[:240], title[:240], 1
        while title in sections:
            n += 1
            title = f'{base} ({n})'
        sections.append(title)
        parts.append(title)

    for block in content['blocks']:
        kind = block['type']
        if kind in ('explanation', 'feedback'):
            heading(block['title'] or labels['summary' if kind == 'feedback' else 'material'])
            parts.extend(paragraph(p) for p in plain(block['text']).split('\n\n') if p.strip())
        elif kind == 'code_example':
            heading(block['title'] or labels['example'])
            if block['text']:
                parts.append(paragraph(plain(block['text'])))
            parts.append(paragraph(block['code']))
            notes.append('code_as_text')
        elif kind == 'diagram':
            heading(block['title'] or labels['material'])
            parts.append(paragraph('\n'.join([plain(block['text']), *(f'{i}. {plain(s)}' for i, s in enumerate(block['steps'], 1))])))
        elif kind in ('image', 'video'):
            media = block['media']  # Studio lessons show the link; the author may upload an own file instead.
            parts.append(paragraph('\n'.join([plain(block['text']), f"{media['title']} ({media['credit']}) — {media['page']}"])))
            notes.append('media_as_link')
        elif kind == 'resource':
            source = Source.objects.filter(pk=block['source_id']).first()
            parts.append(paragraph(' — '.join(v for v in (block['title'] or (source.title if source else ''), block['text'],
                                                          source.url if source else '') if v)))
        elif kind == 'practice':
            steps = '\n'.join(f'{i}. {s}' for i, s in enumerate(block['steps'], 1))
            assignments.append({'type': 'text', 'description': plain(f"{block['title'] or labels['practice']}\n{block['text']}\n{steps}")})
        elif block['question_type'] == 'short':
            # Official quizzes support choices only: keep the task for manual review instead of dropping it.
            assignments.append({'type': 'text', 'description': f"{labels['quiz']}\n{plain(block['text'])}"})
            notes.append('short_as_assignment')
        else:
            key = grading[block['id']]
            questions.append({'text': plain(block['text']), 'type': block['question_type'], 'explanation': plain(key['explanation']),
                              'choices': [{'text': plain(c['text']), 'is_correct': c['id'] in key['correct']} for c in block['choices']]})
            if block['verification'] != 'source':
                notes.append('key_without_source')
    cited = Source.objects.filter(pk__in=content['sources']).order_by('order', 'pk')
    lines = [f'{s.title} — {s.url}' if s.url else s.title for s in cited]
    if lines:
        heading(labels['sources'])
        parts.append('\n'.join(lines))
    else:
        notes.append('no_sources')
    if content['warnings']:
        notes.append('has_warnings')
    lesson = {'title': plain(unit.outline['title']), 'text_content': '\n\n'.join(parts), 'learning_content': {
        'content_language': content['language'], 'source_sections': sections, 'objectives': [plain(o) for o in content['objectives']], 'interactions': []}}
    quiz = {'title': f"{labels['quiz']}: {plain(unit.outline['title'])}"[:255], 'instructions': labels['check'],
            'passing_percentage': 70, 'questions': questions} if questions else None
    return lesson, quiz, assignments, sorted(set(notes))


def import_hash(plan, units):
    return digest([plan.revision.content_hash, [[u.key, u.current.content_hash] for u in units]])


def preview(plan):
    """Exact content identity plus everything the instructor should know before importing."""
    if plan.status != 'active':
        raise PlanConflict('plan_not_confirmed')
    units = list(plan.units.filter(active=True).select_related('current'))
    missing = [u.key for u in units if u.current_id is None or u.status == 'generating']
    report = [{'key': u.key, 'title': u.outline['title'], 'origin': u.current.origin, 'notes': convert(u, plan.language)[3],
               'questions': len((convert(u, plan.language)[1] or {'questions': []})['questions']),
               'assignments': len(convert(u, plan.language)[2])} for u in units if u.current_id]
    content_hash = None if missing or not units else import_hash(plan, units)
    if content_hash and not plan.imported_course_id:
        with transaction.atomic():
            writer()
            request_approval(plan, 'import_course', content_hash)
    return {'ready': content_hash is not None, 'missing': missing, 'content_hash': content_hash, 'units': report,
            'imported_course': plan.imported_course_id}


def import_course(plan, content_hash, fields):
    """Create the course atomically. Returns (course, created); never publishes anything."""
    with transaction.atomic():
        writer()
        plan = LearningPlan.objects.select_related('revision').get(pk=plan.pk)
        if plan.imported_course_id:
            if plan.import_hash != content_hash:
                raise PlanConflict('already_imported')
            return plan.imported_course, False
        if plan.status != 'active':
            raise PlanConflict('plan_not_confirmed')
        units = list(plan.units.filter(active=True).select_related('current'))
        if not units or any(u.current_id is None or u.status == 'generating' for u in units):
            raise PlanConflict('units_not_ready')
        if import_hash(plan, units) != content_hash:
            raise PlanConflict('draft_changed')
        if not consume_approval(plan, 'import_course', content_hash):
            raise PlanConflict('approval_mismatch')
        curriculum = plan.revision.content
        data = validated(CourseWriteSerializer, {'title': curriculum['title'], 'description': curriculum['description'],
                                                 'language': plan.language, **fields})
        course = create_course(plan.owner, dict(data))
        module = None
        for unit in units:
            title = unit.outline['module'] or LABELS[plan.language]['module']
            if module is None or module.title != title[:255]:
                module = Module.objects.create(course=course, title=title[:255], order=course.modules.count() + 1)
            lesson_data, quiz, assignments, _ = convert(unit, plan.language)
            lesson = save_lesson(Lesson(module=module, order=module.lessons.count() + 1),
                                 dict(validated(LessonWriteSerializer, lesson_data)))
            if quiz:
                save_quiz(lesson, None, dict(validated(QuizWriteSerializer, quiz)))
            for assignment in assignments:
                lesson.assignments.create(**validated(AssignmentWriteSerializer, assignment))
        # The existing editorial gate keeps this blocked until sources and answers are reviewed.
        CourseImport.objects.create(course=course, source_name='AI Course Architect draft', source_sha256=content_hash,
                                    manifest_sha256=plan.revision.content_hash, content_sha256=fingerprint(course),
                                    version=VERSION, content_language=plan.language, review_approved=False)
        plan.imported_course, plan.import_hash = course, content_hash
        plan.save(update_fields=['imported_course', 'import_hash', 'updated_at'])
        return course, True
