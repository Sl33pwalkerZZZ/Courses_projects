"""Instructor generator: review, edit and a safe one-time import into Studio."""
import io
import json
import uuid
from unittest.mock import patch

from django.test import override_settings
from agent_core.models import AgentRun
from agent_core.providers.base import ProviderError
from agent_core.runner import ToolRejected
from certificates.models import Certificate
from courses.models import Course, CourseImport
from learning.models import LearningPlan
from learning.tasks import build_task
from progress.models import Enrollment
from scripts.agent_demo.runtime import MockProvider
from .base import DRAFTS, PATHS, LearningCase


class DraftTests(LearningCase):
    def test_course_lesson_is_saved_after_a_dropped_model_connection(self):
        plan = self.confirmed(course=True, work=False)
        provider = MockProvider()
        complete = provider.complete
        def drop_first(*args, **kwargs):
            provider.complete = complete
            raise ProviderError('provider_network', retry_after=0.01)

        provider.complete = drop_first
        self.work(provider)
        unit = self.unit(plan)
        self.assertEqual((unit.status, unit.current.number), ('ready', 1))
        self.assertEqual(unit.run.status, 'succeeded')

    @override_settings(LEARNING_RUNS_PER_HOUR=1)
    def test_hourly_quota_bypass_applies_only_to_course_generation(self):
        self.create(course=True)
        client = self.api(self.author)
        self.assertEqual(client.post(DRAFTS, self.brief(), format='json').status_code, 429)
        with self.settings(LEARNING_COURSE_TEST_NO_QUOTAS=True):
            self.assertEqual(client.post(PATHS, self.request(), format='json').status_code, 429)
            self.assertEqual(client.post(DRAFTS, self.brief(), format='json').status_code, 201)

    @override_settings(LEARNING_WEB_SEARCH_ENABLED=True, LEARNING_SEARCH_PROVIDER='tavily')
    def test_tavily_sources_and_test_quota_for_course_outline_and_lesson(self):
        self.confirmed(course=True, work=False)
        rows = [{'title': 'Python', 'url': 'https://docs.python.org/3/', 'content': 'Python tutorial'}]

        def transport(request, timeout):
            self.assertEqual(json.loads(request.data)['query'], 'Python')
            return io.BytesIO(json.dumps({'results': rows}).encode())

        with patch.dict('os.environ', {'TAVILY_API_KEY': 'synthetic'}), patch(
                'learning.web.build_opener') as opener:
            opener.return_value.open.side_effect = transport
            for task_name in ('course_plan', 'course_unit'):
                run = AgentRun.objects.get(owner=self.author, task=task_name)
                task = build_task(run, external=True, origin='groq')
                for _ in range(2):
                    found = task.execute('search_web', {'query': 'Python'})
                with self.assertRaises(ToolRejected):
                    task.execute('search_web', {'query': 'Python'})
                with self.settings(LEARNING_COURSE_TEST_NO_QUOTAS=True):
                    self.assertEqual(task.execute('search_web', {'query': 'Python'}), found)
                self.assertEqual(found[0]['snippet'], 'Python tutorial')
                self.assertIn(found[0]['source_id'], task.found)

    def ready(self, **options):
        plan = self.confirmed(course=True, **options)
        self.api(self.author).post(self.url(plan, 'prepare-all/'))
        while self.work():
            pass
        self.assertEqual(plan.units.filter(status='ready').count(), plan.units.count())
        return plan

    def importing(self, plan, **changes):
        review = self.api(self.author).get(self.url(plan, 'import/')).data
        return self.api(self.author).post(self.url(plan, 'import/'), {'content_hash': review['content_hash'], 'confirm': True,
            'direction': self.direction.pk, 'enrollment_mode': 'approval', **changes}, format='json')

    def test_ten_lessons_become_one_ordinary_unpublished_course(self):
        plan = self.ready(lessons=10)
        before = Course.objects.filter(is_published=True).count()
        report = self.api(self.author).get(self.url(plan, 'import/')).data['units']
        first, again = self.importing(plan), self.importing(plan)
        self.assertEqual((first.status_code, again.status_code, first.data['course']), (201, 200, again.data['course']), first.data)
        course = Course.objects.get(pk=first.data['course'])
        self.assertEqual((course.author, course.is_published), (self.author, False))
        lessons = [l for m in course.modules.all() for l in m.lessons.all()]
        self.assertEqual(len(lessons), 10)
        for lesson in lessons:
            self.assertGreater(len(lesson.text_content), 600)
            self.assertTrue(lesson.assignments.exists())
            self.assertIn('https://docs.python.org/3/', lesson.text_content)
        self.assertGreaterEqual(sum(hasattr(l, 'quiz') and l.quiz is not None for l in lessons), 9)
        self.assertEqual([(row['questions'], row['assignments']) for row in report],
                         [(l.quiz.questions.count() if getattr(l, 'quiz', None) else 0, l.assignments.count()) for l in lessons])
        self.assertFalse(CourseImport.objects.get(course=course).review_approved)
        self.assertEqual((Course.objects.filter(is_published=True).count(), Enrollment.objects.count(), Certificate.objects.count()), (before, 0, 0))
        # The existing Studio opens it, and the editorial gate still blocks publication.
        studio = self.api(self.author)
        self.assertEqual(studio.get(f'/api/studio/courses/{course.pk}/').status_code, 200)
        refused = studio.post(f'/api/studio/courses/{course.pk}/publish/', {}, format='json')
        self.assertGreaterEqual(refused.status_code, 400)
        course.refresh_from_db()
        self.assertFalse(course.is_published)
        self.assertEqual(self.api(self.colleague).get(f'/api/studio/courses/{course.pk}/').status_code, 404)

    def test_import_needs_confirmation_and_the_reviewed_content(self):
        plan = self.ready()
        self.assertEqual(self.importing(plan, confirm=False).status_code, 400)
        self.assertEqual(self.importing(plan, is_published=True).status_code, 400)
        stale = self.api(self.author).get(self.url(plan, 'import/')).data['content_hash']
        unit = self.api(self.author).get(self.url(plan, 'units/u01/')).data
        unit['content']['blocks'][0]['text'] += ' Дополнение преподавателя.'
        saved = self.api(self.author).put(self.url(plan, 'units/u01/'), {'version': 1, 'content': unit['content']}, format='json')
        self.assertEqual((saved.status_code, saved.data['version'], saved.data['origin']), (200, 2, 'edit'), saved.data)
        self.assertEqual(self.importing(plan, content_hash=stale).data['error'], 'draft_changed')
        self.assertEqual(self.importing(plan).status_code, 201)
        self.assertIn('Дополнение преподавателя', Course.objects.get(ai_draft=plan).modules.first().lessons.first().text_content)
        conflict = self.api(self.author).put(self.url(plan, 'units/u01/'), {'version': 2, 'content': unit['content']}, format='json')
        self.assertEqual(conflict.status_code, 409)

    def test_unfinished_draft_cannot_be_imported(self):
        plan = self.confirmed(course=True)
        review = self.api(self.author).get(self.url(plan, 'import/')).data
        self.assertEqual((review['ready'], review['content_hash'], len(review['missing'])), (False, None, 2))
        self.assertEqual(self.importing(plan, content_hash='a' * 64).status_code, 409)
        self.assertFalse(Course.objects.filter(author=self.author).exists())

    def test_editing_is_versioned_validated_and_private(self):
        plan = self.ready()
        client = self.api(self.author)
        content = client.get(self.url(plan, 'units/u01/')).data['content']
        self.assertIn('correct', json.dumps(content))
        for change in ({'blocks': content['blocks'][:2]}, {'source_ids': ['bl-01-interface']}, {'script': 'x'}):
            self.assertEqual(client.put(self.url(plan, 'units/u01/'), {'version': 1, 'content': {**content, **change}}, format='json').status_code, 400)
        self.assertEqual(client.put(self.url(plan, 'units/u01/'), {'version': 5, 'content': content}, format='json').status_code, 409)
        self.assertEqual(self.api(self.colleague).get(self.url(plan, 'units/u01/')).status_code, 404)
        self.assertEqual(self.api(self.student).get(self.url(plan, 'units/u01/')).status_code, 403)

    def test_one_lesson_can_be_regenerated(self):
        plan = self.ready()
        self.api(self.author).post(self.url(plan, 'units/u02/prepare/'), {'idempotency_key': str(uuid.uuid4())}, format='json')
        self.work()
        self.assertEqual([self.unit(plan, k).current.number for k in ('u01', 'u02', 'u03')], [1, 2, 1])

    def test_lesson_count_is_enforced_by_the_server(self):
        from .base import Scripted
        from .test_paths import SEARCH, curriculum
        plan = self.create(course=True, provider=Scripted(*SEARCH, ('propose_curriculum', curriculum()), 'stop'))
        self.assertEqual((plan.status, LearningPlan.objects.get().revisions.count()), ('failed', 0))
