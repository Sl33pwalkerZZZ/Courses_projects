"""Shared synthetic fixtures. No network, no working database, no real users."""
import json
import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from agent_core.models import AgentRun
from agent_core.providers.base import Completion, ToolCall
from agent_core.spend import LocalBudget
from agent_core.worker import process_one
from courses.models import Course, Direction, Lesson, Module
from learning.models import LearningPlan, PlanUnit
from learning.sources import load_packs
from progress.models import Enrollment
from scripts.agent_demo.runtime import MockProvider

PATHS, DRAFTS = '/api/learning/paths/', '/api/studio/ai-courses/'


class Scripted:
    """Plays fixed tool calls; a callable step receives the messages seen so far."""
    label = 'mock'

    def __init__(self, *steps):
        self.steps, self.seen, self.tools, self.required = list(steps), [], [], []

    def complete(self, messages, tools, *, max_output, must_call=None):
        self.required.append(must_call)
        self.seen.append(json.dumps(messages, ensure_ascii=False))
        self.tools.append({t['function']['name'] for t in tools})
        step = self.steps.pop(0) if self.steps else 'stop'
        if callable(step):
            step = step(messages)
        if isinstance(step, BaseException):
            raise step
        if isinstance(step, str):
            return Completion(step, (), 'stop', 5, 5)
        name, arguments = step
        return Completion(None, (ToolCall(f'c{len(self.seen)}', name, arguments),), 'tool_calls', 5, 5)


class LearningCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_packs()
        User = get_user_model()
        cls.student = User.objects.create_user(username='learner', password='synthetic-pass-1')
        cls.other = User.objects.create_user(username='stranger', password='synthetic-pass-2')
        cls.author = User.objects.create_user(username='teacher', password='synthetic-pass-3', role='author')
        cls.colleague = User.objects.create_user(username='colleague', password='synthetic-pass-4', role='author')
        cls.direction = Direction.objects.create(name='Synthetic', slug='synthetic')
        cls.course = Course.objects.create(title='Python: первые шаги', slug='py-first', description='d', author=cls.colleague,
                                           direction=cls.direction, is_published=True)
        module = Module.objects.create(course=cls.course, title='m', order=1)
        cls.lesson = Lesson.objects.create(module=module, title='Закрытый урок о квазарах', order=1,
                                           text_content='Секретный материал: квазары излучают энергию аккреции.')

    def setUp(self):
        MockProvider.delay = 0

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def work(self, provider=None):
        return process_one(provider=provider or MockProvider(), budget=LocalBudget)

    def request(self, **changes):
        return {'goal': 'Хочу изучить Python с нуля', 'minutes': 30, 'level': 'beginner', 'language': 'ru',
                'idempotency_key': str(uuid.uuid4()), **changes}

    def brief(self, **changes):
        return self.request(**{'goal': 'Основы Python для начинающих', 'audience': 'Студенты', 'lessons': 3, **changes})

    def create(self, user=None, provider=None, course=False, **changes):
        base = DRAFTS if course else PATHS
        client = self.api(user or (self.author if course else self.student))
        response = client.post(base, (self.brief if course else self.request)(**changes), format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.work(provider)
        return LearningPlan.objects.get(pk=response.data['id'])

    def url(self, plan, tail=''):
        return f"{DRAFTS if plan.kind == 'course' else PATHS}{plan.pk}/{tail}"

    def exact(self, plan):
        revision = plan.revisions.first()
        return {'number': revision.number, 'content_hash': revision.content_hash}

    def confirmed(self, work=True, **options):
        plan = self.create(**options)
        response = self.api(plan.owner).post(self.url(plan, 'confirm/'), self.exact(plan), format='json')
        self.assertEqual(response.status_code, 200, response.data)
        if work:
            self.work()
        plan.refresh_from_db()
        return plan

    def unit(self, plan, key='u01'):
        return PlanUnit.objects.select_related('current', 'plan').get(plan=plan, key=key)

    def quiz(self, unit):
        """(block id, correct answer, wrong answer) of the first choice question."""
        block = next(b for b in unit.current.content['blocks'] if b['type'] == 'quiz' and b['question_type'] == 'single')
        right = unit.current.grading[block['id']]['correct']
        wrong = [c['id'] for c in block['choices'] if c['id'] not in right][:1]
        return block['id'], {'choices': right}, {'choices': wrong}

    def answer(self, unit, answer, block_id, user=None, **changes):
        data = {'submission_id': str(uuid.uuid4()), 'block_id': block_id, 'version': unit.current.number, 'answer': answer, **changes}
        return self.api(user or unit.plan.owner).post(self.url(unit.plan, f'units/{unit.key}/attempts/'), data, format='json')

    def last_run(self):
        return AgentRun.objects.order_by('-created_at').first()

    def learn(self, user, course=None):
        return Enrollment.objects.create(student=user, course=course or self.course)
