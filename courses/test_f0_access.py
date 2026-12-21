"""Synthetic catalog and lesson-access regressions; no working course data."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from courses.models import Course, Direction, Lesson, Module
from progress.models import Enrollment, EnrollmentRequest


class F0CatalogAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model()
        cls.author = users.objects.create_user(username='f0-author', role='author')
        cls.student = users.objects.create_user(username='f0-student')
        direction = Direction.objects.create(name='Synthetic AI', slug='f0-ai')
        cls.course = Course.objects.create(title='Медиа: synthetic course', slug='f0-course',
            description='Synthetic public example', direction=direction, author=cls.author,
            is_published=True)
        cls.draft = Course.objects.create(title='Hidden synthetic draft', slug='f0-draft',
            direction=direction, author=cls.author, is_published=False)
        module = Module.objects.create(course=cls.course, title='Synthetic module', order=1)
        cls.lesson = Lesson.objects.create(module=module, title='Synthetic lesson',
            text_content='Protected synthetic content', order=1)
        other_module = Module.objects.create(course=cls.draft, title='Other module', order=1)
        cls.other_lesson = Lesson.objects.create(module=other_module, title='Other lesson',
            text_content='Other protected content', order=1)

    def setUp(self):
        self.client = APIClient()

    def test_one_public_course_and_no_draft_in_catalog(self):
        response = self.client.get('/api/courses/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([c['id'] for c in response.data], [self.course.id])
        self.assertNotIn('text_content', str(response.data))

    def test_multiple_synthetic_courses_preserve_published_only_visibility(self):
        another = Course.objects.create(title='Another public course', slug='f0-second',
            direction=self.course.direction, author=self.author, is_published=True)
        self.client.force_authenticate(self.student)
        data = self.client.get('/api/courses/').data
        self.assertEqual({c['id'] for c in data}, {self.course.id, another.id})
        self.assertNotIn(self.draft.id, {c['id'] for c in data})

    def test_anonymous_and_unenrolled_lesson_access_remains_denied(self):
        self.assertEqual(self.client.get(f'/api/lessons/{self.lesson.id}/').status_code, 401)
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(f'/api/lessons/{self.lesson.id}/').status_code, 403)
        self.assertEqual(self.client.get(f'/api/courses/{self.draft.slug}/').status_code, 404)

    def test_pending_request_is_not_lesson_access(self):
        EnrollmentRequest.objects.create(student=self.student, course=self.course,
            message='Synthetic application for isolated access testing')
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(f'/api/lessons/{self.lesson.id}/').status_code, 403)

    def test_enrollment_opens_only_the_correct_course(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(f'/api/lessons/{self.lesson.id}/').status_code, 200)
        self.assertIn(self.client.get(f'/api/lessons/{self.other_lesson.id}/').status_code, [403, 404])
