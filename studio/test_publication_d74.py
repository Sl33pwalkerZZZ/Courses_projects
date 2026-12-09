"""D7.4 contract regression; synthetic records in Django's isolated test DB."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from courses.models import CourseImport
from studio import tests as fixtures


class PublicationWorkflowTests(TestCase):
    setUp = fixtures.StudioTests.setUp
    url = fixtures.StudioTests.url
    make_quiz = fixtures.StudioTests.make_quiz
    request_publication = fixtures.StudioTests.request_publication

    def test_seven_gates_no_media_assignment_or_certificate_prerequisite(self):
        self.make_quiz()
        response = self.client.get(self.url(f'courses/{self.course.pk}/publication/'))
        gates = {item['key']: item['met'] for item in response.data['requirements']}
        self.assertEqual(set(gates), {'title', 'description', 'curriculum', 'lesson_content', 'assessment', 'source_reviewed', 'assessment_reviewed'})
        self.assertTrue(all(value for key, value in gates.items() if key != 'assessment_reviewed'))
        self.assertFalse(gates['assessment_reviewed'])
        self.assertTrue(self.request_publication().status_code == 201)
        self.course.refresh_from_db()
        self.assertFalse(self.course.is_published)

    def test_stale_pending_acknowledgement_rejection_and_fresh_approval(self):
        self.make_quiz()
        CourseImport.objects.create(course=self.course, source_name='synthetic.docx', source_sha256='d'*64, manifest_sha256='e'*64, content_sha256='f'*64, version='qa')
        first = self.request_publication()
        self.assertEqual(first.status_code, 201)
        path = self.url(f'courses/{self.course.pk}/publication/')
        self.assertTrue(all(item['met'] for item in self.client.get(path).data['requirements']))
        self.client.patch(self.url(f'lessons/{self.lesson.pk}/'), {'text_content': 'Changed synthetic content'}, format='json')
        current = self.client.get(path).data
        self.assertEqual(current['requests'][0]['status'], 'pending')
        self.assertFalse(next(item['met'] for item in current['requirements'] if item['key'] == 'assessment_reviewed'))
        self.assertEqual(self.request_publication().status_code, 400)
        self.client.force_authenticate(self.admin)
        decision = self.url(f"reviews/{first.data['id']}/decision/")
        self.assertEqual(self.client.post(decision, {'decision': 'approve'}, format='json').status_code, 400)
        self.assertEqual(self.client.post(decision, {'decision': 'reject', 'note': 'Submit the changed course again'}, format='json').status_code, 200)
        self.client.force_authenticate(self.author)
        second = self.request_publication()
        self.assertEqual(second.status_code, 201)
        self.client.force_authenticate(self.admin)
        decision = self.url(f"reviews/{second.data['id']}/decision/")
        self.assertEqual(self.client.post(decision, {'decision': 'approve'}, format='json').status_code, 200)
        self.assertEqual(self.client.post(decision, {'decision': 'approve'}, format='json').status_code, 400)
        self.course.refresh_from_db()
        self.assertTrue(self.course.is_published)

    def test_permissions_revocation_ownership_and_private_error_headers(self):
        self.make_quiz()
        request = self.request_publication()
        decision = self.url(f"reviews/{request.data['id']}/decision/")
        path = self.url(f'courses/{self.course.pk}/publication/')
        staff = get_user_model().objects.create_user(username='only-staff', is_staff=True)
        for user, expected in [(None, 401), (self.student, 403), (staff, 403), (self.other, 404), (self.author, 200), (self.admin, 200)]:
            self.client.force_authenticate(user)
            response = self.client.get(path)
            self.assertEqual(response.status_code, expected)
            self.assertIn('private', response['Cache-Control'])
            self.assertIn('no-store', response['Cache-Control'])
            if user not in [self.admin]:
                self.assertIn(self.client.post(decision, {'decision': 'approve'}, format='json').status_code, [401,403])
        self.author.role = 'student'
        self.author.save(update_fields=['role'])
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.post(path, {'assessment_reviewed': True}, format='json').status_code, 403)
