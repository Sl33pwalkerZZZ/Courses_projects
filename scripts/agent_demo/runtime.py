"""Local deterministic provider; real registry, database, worker and events."""
import ipaddress
import json
import socket
import time


def isolate_network():
    """Defence in depth for QA, not a production sandbox."""
    original = socket.socket.connect
    original_ex = socket.socket.connect_ex

    def allowed(address):
        if not isinstance(address, tuple):  # local Unix socket
            return True
        try:
            return ipaddress.ip_address(address[0]).is_loopback
        except ValueError:
            return address[0] == 'localhost'

    def connect(sock, address):
        if not allowed(address):
            raise RuntimeError('MOCK demo forbids non-loopback connections')
        return original(sock, address)

    def connect_ex(sock, address):
        if not allowed(address):
            raise RuntimeError('MOCK demo forbids non-loopback connections')
        return original_ex(sock, address)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex


class MockProvider:
    label = 'mock'  # Shown as the origin of everything it produces; never presented as live.
    delay = 0.35

    def complete(self, messages, tools, *, max_output, must_call=None):
        from agent_core.providers.base import Completion, ToolCall, ProviderError
        goal = messages[1]['content'].lower()
        time.sleep(4 if 'demo-slow' in goal else self.delay)
        if 'demo-error' in goal:
            raise ProviderError('provider_network')
        if {'propose_curriculum', 'submit_unit', 'offer_explanation'} & {t['function']['name'] for t in tools}:
            from scripts.agent_demo.mock_architect import next_step
            return next_step(messages, tools)
        results = [json.loads(m['content']) for m in messages if m['role'] == 'tool']
        offered = {t['function']['name'] for t in tools}
        if not results:
            name = 'get_my_learning_context'
            return Completion(None, (ToolCall('mock-context', name, {}),), 'tool_calls', 10, 10)
        if len(results) == 1 and 'read_authorized_lesson_excerpt' in offered and results[0]:
            ids = results[0][0].get('lesson_ids', [])
            if ids:
                return Completion(None, (ToolCall('mock-read', 'read_authorized_lesson_excerpt',
                                                  {'lesson_id': ids[0]}),), 'tool_calls', 10, 10)
        detail = results[-1]
        text = detail.get('excerpt', '') if isinstance(detail, dict) else 'План: откройте свой синтетический курс и первый урок.'
        return Completion('MOCK — детерминированный ответ, НЕ Groq. ' + text,
                          (), 'stop', 10, 10)


def seed(password):
    from django.contrib.auth import get_user_model
    from courses.models import Course, Direction, Module, Lesson
    from progress.models import Enrollment, LessonProgress
    from django.utils import timezone
    User = get_user_model()
    if User.objects.exists() or Course.objects.exists():
        raise RuntimeError('Seed requires an empty isolated database')
    author = User.objects.create_user(username='demo_instructor', password=password, role='author')
    student = User.objects.create_user(username='demo_student', password=password)
    direction = Direction.objects.create(name='MOCK learning', slug='mock-learning')
    course = Course.objects.create(title='MOCK — учебная мастерская', slug='mock-workshop',
        description='Только синтетические данные демонстрации.', author=author,
        direction=direction, is_published=True, enrollment_mode='open')
    module = Module.objects.create(course=course, title='MOCK — основы', order=1)
    first = Lesson.objects.create(module=module, title='Информация и практика', order=1,
        text_content='MOCK: разделите задачу на цель, исходные данные и проверяемый результат.')
    Lesson.objects.create(module=module, title='Проверка результата', order=2,
        text_content='MOCK: сравните результат с заранее выбранными критериями.')
    python = Course.objects.create(title='MOCK — Python: первые шаги', slug='mock-python',
        description='Синтетический курс каталога для проверки рекомендаций.', author=author,
        direction=direction, is_published=True, enrollment_mode='open')
    start = Module.objects.create(course=python, title='MOCK — начало', order=1)
    Lesson.objects.create(module=start, title='Первая программа', order=1,
        text_content='MOCK: функция print выводит значение на экран.')
    for user in (student, author):
        enrollment = Enrollment.objects.create(student=user, course=course)
        LessonProgress.objects.create(enrollment=enrollment, lesson=first, completed_at=timezone.now())


def seed_sources():
    from learning.sources import load_packs
    return load_packs()
