"""The generator on the main site: closed for students, off without a grant, limited per person."""
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from agent_core.feasibility import ProofError
from agent_core.models import AgentRun, AgentSpend
from agent_core.policy import POLICIES
from agent_core.service import RunRefused, enqueue
from agent_core.spend import MvpBudget, save_grant, switch_grant
from config.generator import generator_settings
from .base import DRAFTS, PATHS, LearningCase


class GrantTests(SimpleTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def settings_for(self, argv=('manage.py', 'runserver')):
        return generator_settings('/unused', {'GENERATOR_ROOT': str(self.root)}, list(argv))

    def test_off_without_a_grant_and_for_tests(self):
        self.assertFalse(self.settings_for()['AGENT_RUNTIME_ENABLED'])
        path = self.root / 'authorization.json'
        for broken in ('', '[]', '{"budget": {}}', '{"enabled": "yes"}'):
            path.write_text(broken, encoding='utf-8')
            self.assertEqual(self.settings_for()['AGENT_PROVIDER_MODE'], 'off')
        save_grant(path, 'synthetic grant', 1, 10, usd_per_day=0.5, web_search=True)
        on = self.settings_for()
        self.assertEqual((on['AGENT_PROVIDER_MODE'], on['AGENT_USER_USD_PER_DAY'], on['AGENT_STAFF_ONLY'], on['LEARNING_WEB_SEARCH_ENABLED']),
                         ('live', 0.5, True, True))
        self.assertIsNone(self.settings_for(('manage.py', 'test'))['AGENT_MVP_BUDGET'])
        self.assertTrue(switch_grant(path, False))
        self.assertFalse(self.settings_for()['AGENT_LIVE_ENABLED'])
        self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['budget']['usd'], 1)

    def test_a_wrong_limit_is_not_saved(self):
        for usd, requests, daily in ((50, 10, 1), (1, 0, 1), (1, 10, 0), (1, 10, 9)):
            with self.subTest(usd=usd, daily=daily), self.assertRaises(ProofError):
                save_grant(self.root / 'x.json', 'synthetic grant', usd, requests, usd_per_day=daily)
        self.assertEqual(list(self.root.iterdir()), [])


@override_settings(AGENT_STAFF_ONLY=True)
class StaffOnlyTests(LearningCase):
    def test_students_and_guests_see_no_generator(self):
        from rest_framework.test import APIClient
        for client in (self.api(self.student), APIClient()):
            for url in (PATHS, DRAFTS, '/api/agents/runs/'):
                self.assertEqual(client.get(url).status_code, 404)
            self.assertEqual(client.post(PATHS, self.request(), format='json').status_code, 404)
        self.assertFalse(AgentRun.objects.exists())

    def test_instructor_and_superuser_may_use_it(self):
        self.other.is_superuser = True
        self.other.save()
        for user in (self.author, self.other):
            self.assertEqual(self.api(user).get(DRAFTS).status_code, 200)
            self.assertEqual(self.api(user).get(PATHS).status_code, 200)

    def test_withdrawn_role_stops_queued_work(self):
        with self.assertRaisesRegex(RunRefused, 'agent_access_denied'):
            enqueue(self.student, task='course_unit', goal='x', key='00000000-0000-4000-8000-000000000001')

    @override_settings(AGENT_BUDGET_PATH=None)
    def test_pilot_chat_is_refused_without_its_own_allowance(self):
        answer = self.api(self.author).post('/api/agents/runs/', {'profile': 'tutor', 'goal': 'x',
                                            'idempotency_key': '00000000-0000-4000-8000-000000000002'}, format='json')
        self.assertEqual((answer.status_code, answer.data['error']), (503, 'provider_off'))

    @override_settings(AGENT_MVP_BUDGET={'authorization': 'synthetic', 'usd': 5, 'requests': 100}, AGENT_USER_USD_PER_DAY=0.01)
    def test_daily_limit_belongs_to_one_person(self):
        self.api(self.author).post(PATHS, self.request(), format='json')
        self.api(self.colleague).post(PATHS, self.request(), format='json')
        first, second = (MvpBudget(AgentRun.objects.get(owner=u), POLICIES['path_plan']) for u in (self.author, self.colleague))
        first._reserve('m', 1, 1, 6_000_000)
        with self.assertRaisesRegex(ProofError, '^budget_day$'):
            first._reserve('m', 1, 1, 6_000_000)
        second._reserve('m', 1, 1, 6_000_000)
        AgentSpend.objects.update(created_at='2020-01-01T00:00:00Z')
        first._reserve('m', 1, 1, 6_000_000)


class CommandTests(SimpleTestCase):
    def test_setup_copies_the_database_before_changing_it(self):
        with TemporaryDirectory() as folder:
            root, order = Path(folder), []
            link = sqlite3.connect(root / 'site.sqlite3')
            link.executescript("CREATE TABLE t (x); INSERT INTO t VALUES ('kept');")
            link.close()
            from learning.management.commands import generator
            with (override_settings(BASE_DIR=root, GENERATOR_ROOT=root / 'g', DATABASES={'default': {'NAME': root / 'site.sqlite3'}}),
                  patch.object(generator, 'call_command', side_effect=lambda name, **k: order.append(
                      (name, len(list((root / '.local-course-backups').iterdir())))))):
                call_command('generator', 'setup', stdout=StringIO())
                self.assertEqual(order, [('migrate', 1), ('load_learning_sources', 1)])
                with self.assertRaises(CommandError):
                    call_command('generator', 'authorize', '--name', 'x', '--usd', '99', '--requests', '1')
                self.assertFalse((root / 'g/authorization.json').exists())
            copy = sqlite3.connect(next((root / '.local-course-backups').iterdir()))
            self.assertEqual(copy.execute('SELECT x FROM t').fetchall(), [('kept',)])
            copy.close()
