"""Real parallel requests against one SQLite file: exactly one effect each."""
from concurrent.futures import ThreadPoolExecutor
import uuid
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from agent_core.models import AgentRun
from agent_core.spend import LocalBudget
from agent_core.worker import process_one
from courses.models import Course, Direction
from learning.models import LearningBlockAttempt, LearningPlan
from learning.sources import load_packs
from scripts.agent_demo.runtime import MockProvider


class ParallelTests(TransactionTestCase):
    def setUp(self):
        MockProvider.delay = 0
        load_packs()
        self.author = get_user_model().objects.create_user(username='parallel', role='author')
        self.direction = Direction.objects.create(name='p', slug='p')

    def together(self, method, url, data, count=4):
        def call(_):
            try:
                client = APIClient(raise_request_exception=False)
                client.force_authenticate(self.author)
                return getattr(client, method)(url, data, format='json').status_code
            finally:
                connection.close()
        with ThreadPoolExecutor(count) as pool:
            return sorted(pool.map(call, range(count)))

    def work(self):
        while process_one(provider=MockProvider(), budget=LocalBudget):
            pass

    def test_parallel_create_confirm_attempt_and_import(self):
        base = '/api/studio/ai-courses/'
        data = {'goal': 'Основы Python', 'minutes': 30, 'level': 'beginner', 'language': 'ru', 'audience': 'a', 'lessons': 2,
                'idempotency_key': str(uuid.uuid4())}
        codes = self.together('post', base, data)
        self.assertEqual((codes.count(201), LearningPlan.objects.count(), AgentRun.objects.count()), (1, 1, 1), codes)
        self.work()
        plan = LearningPlan.objects.get()
        url, revision = f'{base}{plan.pk}/', plan.revisions.first()
        self.together('post', url + 'confirm/', {'number': 1, 'content_hash': revision.content_hash})
        self.assertEqual((plan.units.count(), AgentRun.objects.filter(task='course_unit').count()), (2, 1))
        self.work()
        self.together('post', url + 'prepare-all/', {})
        self.work()
        self.assertEqual(plan.units.filter(status='ready').count(), 2)
        client = APIClient()
        client.force_authenticate(self.author)
        content_hash = client.get(url + 'import/').data['content_hash']
        codes = self.together('post', url + 'import/', {'content_hash': content_hash, 'confirm': True, 'direction': self.direction.pk,
                                                       'enrollment_mode': 'approval'})
        self.assertEqual((codes.count(201), Course.objects.count(), Course.objects.get().is_published), (1, 1, False), codes)

    def test_parallel_replay_of_one_answer(self):
        client = APIClient()
        client.force_authenticate(self.author)
        base = '/api/learning/paths/'
        plan = client.post(base, {'goal': 'Python', 'minutes': 30, 'level': 'beginner', 'language': 'ru',
                                  'idempotency_key': str(uuid.uuid4())}, format='json').data
        self.work()
        proposal = client.get(f"{base}{plan['id']}/").data['proposal']
        client.post(f"{base}{plan['id']}/confirm/", {k: proposal[k] for k in ('number', 'content_hash')}, format='json')
        self.work()
        LearningPlan.objects.update(tutor_mode='auto')
        unit = client.get(f"{base}{plan['id']}/units/u01/").data
        block = next(b for b in unit['content']['blocks'] if b['type'] == 'quiz')
        grading = LearningPlan.objects.get().units.get(key='u01').current.grading[block['id']]
        wrong = next(c['id'] for c in block['choices'] if c['id'] not in grading['correct'])
        for _ in range(2):
            self.together('post', f"{base}{plan['id']}/units/u01/attempts/", {'submission_id': str(uuid.uuid4()), 'version': 1,
                          'block_id': block['id'], 'answer': {'choices': [wrong]}})
        self.assertEqual((LearningBlockAttempt.objects.count(), AgentRun.objects.filter(task='tutor_help').count()), (2, 1))
