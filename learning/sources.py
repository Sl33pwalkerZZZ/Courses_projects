"""Permission-aware lexical retrieval. ACL and processing consent are applied before scoring."""
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from agent_core.lexical import query_terms, score
from .models import RunSource, Source, SourceFragment

PACKS = Path(__file__).parent / 'source_packs'
KINDS = ('curated', 'lesson', 'web')  # What the request may allow the agent to use.
EXCERPT = 6000       # Characters returned to the model from one source.
WEB_FRAGMENTS = 12


def lessons_external():
    """Enrolment is not consent: lesson text leaves the server only after an owner decision."""
    return bool(getattr(settings, 'LEARNING_LESSON_EXTERNAL_PROCESSING', False))


def visible(actor, *, external):
    rows = Source.objects.exclude(kind='lesson').filter(Q(owner=None) | Q(owner=actor)).exclude(status='unavailable')
    return rows.filter(external_processing=True) if external else rows


def accessible_lessons(actor, *, external):
    """The same population as courses.permissions.can_access_lesson, minus role previews."""
    from courses.models import Lesson
    if external and not lessons_external():
        return Lesson.objects.none()
    rule = Q(module__course__enrollments__student=actor)
    if actor.role == 'author':
        rule |= Q(module__course__author=actor)
    return Lesson.objects.filter(rule).select_related('module__course').distinct()


def describe(source, relevance=None):
    data = {'source_id': source.pk, 'title': source.title, 'language': source.language, 'status': source.status,
            'kind': source.kind}
    if relevance is not None:
        data['relevance'] = relevance
    return data


def search(actor, query, *, external, limit=8, kinds=KINDS):
    terms = query_terms(query)
    if not terms:
        return []
    ranked = []
    for source in visible(actor, external=external).filter(kind__in=kinds).prefetch_related('fragments')[:600]:
        body = ' '.join(f.text for f in source.fragments.all())
        value = score(terms, source.title, body, source.keywords)
        # A single incidental body word is not relevance.
        if value >= min(4, 2 * len(terms)):
            row = {**describe(source, value), 'topics': [f.locator for f in source.fragments.all()][:4]}
            ranked.append((value, source.order, source.pk, row))
    lessons = accessible_lessons(actor, external=external) if 'lesson' in kinds else []
    for lesson in lessons and lessons.order_by('pk')[:400]:
        value = score(terms, lesson.title, lesson.text_content, lesson.module.course.title)
        if value >= min(4, 2 * len(terms)):
            ranked.append((value, 1000, f'lesson-{lesson.pk}', {
                'source_id': f'lesson-{lesson.pk}', 'title': f'{lesson.module.course.title}: {lesson.title}'[:300],
                'language': '', 'status': 'available', 'kind': 'lesson', 'relevance': value}))
    ranked.sort(key=lambda row: (-row[0], row[1], row[2]))
    return [row[3] for row in ranked[:limit]]


def _lesson_source(actor, pk, *, external):
    from courses.models import Lesson
    from courses.permissions import can_access_lesson
    lesson = Lesson.objects.select_related('module__course').filter(pk=pk).first()
    if lesson is None or not can_access_lesson(actor, lesson) or (external and not lessons_external()):
        return None, []
    version = hashlib.sha256(lesson.text_content.encode()).hexdigest()
    source, _ = Source.objects.update_or_create(pk=f'lesson-{lesson.pk}', defaults={
        'kind': 'lesson', 'lesson': lesson, 'title': f'{lesson.module.course.title}: {lesson.title}'[:300],
        'version': version, 'status': 'read', 'external_processing': lessons_external(),
        'rights': 'Protected course material; current access required', 'retrieved_at': timezone.now()})
    return source, [{'locator': 'lesson', 'text': lesson.text_content[:EXCERPT]}]


def _fetch_web(source):
    """Turn a found page into really read text, or record that it could not be read."""
    from .web import WebError, fetch_page, markdown_copy
    try:
        title, body = fetch_page(source.url)
    except WebError:
        Source.objects.filter(pk=source.pk).update(status='unavailable', retrieved_at=timezone.now())
        return False
    # Short lines of an HTML page are mostly menus; in a Markdown copy they are commands and steps.
    paragraphs = [p for p in body.split('\n') if len(p) > (2 if markdown_copy(source.url) else 60)]
    fragments, chunk = [], ''
    for paragraph in paragraphs:
        if chunk and len(chunk) + len(paragraph) > 1200:
            fragments.append(chunk)
            chunk = ''
        chunk = f'{chunk}\n{paragraph}'.strip()[:1500]
        if len(fragments) >= WEB_FRAGMENTS:
            break
    if chunk and len(fragments) < WEB_FRAGMENTS:
        fragments.append(chunk)
    if not fragments:
        Source.objects.filter(pk=source.pk).update(status='unavailable', retrieved_at=timezone.now())
        return False
    with transaction.atomic():
        source.fragments.all().delete()
        SourceFragment.objects.bulk_create([SourceFragment(source=source, ordinal=i, locator=f'part {i}', text=t)
                                            for i, t in enumerate(fragments, 1)])
        source.status, source.retrieved_at = 'read', timezone.now()
        source.title = title or source.title
        source.version = hashlib.sha256('\n'.join(fragments).encode()).hexdigest()
        source.save()
    return True


def read(actor, source_id, *, external, kinds=KINDS, limit=EXCERPT):
    """Return (source, fragments, templates), or (None, [], []) when not permitted or unreadable."""
    if source_id.startswith('lesson-') and source_id[7:].isdigit():
        if 'lesson' not in kinds:
            return None, [], []
        source, fragments = _lesson_source(actor, int(source_id[7:]), external=external)
        return source, fragments, []
    source = visible(actor, external=external).filter(pk=source_id, kind__in=kinds).first()
    if source is None:
        return None, [], []
    if source.kind == 'web' and source.status == 'discovered' and not _fetch_web(source):
        return None, [], []
    fragments, size = [], 0
    for row in source.fragments.all():
        if size + len(row.text) + len(row.code) > limit:
            break
        size += len(row.text) + len(row.code)
        fragments.append({'locator': row.locator, 'text': row.text, **({'code': row.code} if row.code else {})})
    return source, fragments, source.templates


def record(run, source, *, excerpt=None):
    row, _ = RunSource.objects.get_or_create(run=run, source=source)
    if excerpt is not None:
        row.was_read, row.excerpt = True, excerpt[:9000]
        row.save(update_fields=['was_read', 'excerpt'])


def excerpts_for(run):
    return dict(RunSource.objects.filter(run=run, was_read=True).values_list('source_id', 'excerpt'))


def register_web(actor, rows):
    sources = []
    for row in rows:
        pk = 'web-' + hashlib.sha256(f"{actor.pk}:{row['url']}".encode()).hexdigest()[:16]
        source, created = Source.objects.get_or_create(pk=pk, defaults={
            'kind': 'web', 'title': row['title'], 'url': row['url'], 'owner': actor, 'status': 'discovered',
            'version': hashlib.sha256(row['snippet'].encode()).hexdigest(), 'external_processing': True,
            'rights': row.get('rights', 'Third-party page: cite and link, do not copy'), 'retrieved_at': timezone.now()})
        if not created and source.status == 'unavailable':
            source.status = 'discovered'
            source.save(update_fields=['status'])
        sources.append(source)
    return sources


@transaction.atomic
def load_packs():
    """Idempotently install the reviewed-in-Git source packs."""
    total = 0
    for path in sorted(PACKS.glob('*.json')):
        pack = json.loads(path.read_text(encoding='utf-8'))
        for order, item in enumerate(pack['sources'], 1):
            version = hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            total += 1
            if Source.objects.filter(pk=item['id'], version=version).exists():
                continue
            source, _ = Source.objects.update_or_create(pk=item['id'], defaults={
                'kind': 'curated', 'title': item['title'], 'url': item['url'], 'language': pack['language'],
                'version': version, 'status': 'read', 'owner': None, 'lesson': None, 'external_processing': True,
                'rights': pack['rights'], 'keywords': pack['keywords'] + ' ' + item['keywords'], 'order': order,
                'templates': item['templates'], 'retrieved_at': parse_datetime(pack['checked_at'])})
            source.fragments.all().delete()
            SourceFragment.objects.bulk_create([
                SourceFragment(source=source, ordinal=i, locator=f['locator'], text=f['text'], code=f.get('code', ''))
                for i, f in enumerate(item['fragments'], 1)])
    return total
