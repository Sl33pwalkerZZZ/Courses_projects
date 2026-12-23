"""Owner-authorized MVP allowance: closed by default, reserved before I/O, never refunded on doubt."""
import time
from types import SimpleNamespace
from unittest.mock import Mock
from django.test import override_settings
from agent_core.feasibility import ProofError
from agent_core.models import AgentSpend
from agent_core.policy import POLICIES
from agent_core.providers.base import Completion, ProviderError
from agent_core.providers.pricing import PRICES
from agent_core.runner import _request
from agent_core.spend import MvpBudget, usage
from agent_core.worker import process_one
from .base import PATHS, LearningCase

GRANT = {'authorization': 'synthetic test', 'usd': 0.05, 'requests': 3}


class Provider:
    model, timeout, label = 'openai/gpt-oss-120b', 5, 'live'

    def __init__(self, outcome=None):
        self.outcome, self.calls = outcome or Completion('ok', (), 'stop', 100, 50), 0

    def payload(self, messages, tools, max_output):
        return b'x' * 1000

    def complete(self, messages, tools, *, max_output, must_call=None):
        self.calls += 1
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class SpendTests(LearningCase):
    def setUp(self):
        super().setUp()
        self.api(self.student).post(PATHS, self.request(), format='json')
        self.run_row = self.last_run()

    def spend(self, provider, budget=None):
        budget = budget or MvpBudget(self.run_row, POLICIES['path_plan'], pricing_verifier=lambda model: PRICES[model])
        return budget.complete(provider, [], [], max_output=1000, wall_deadline=time.monotonic() + 60)

    def test_disabled_without_an_explicit_authorization(self):
        provider = Provider()
        for grant in (None, {}, {**GRANT, 'usd': 50}, {**GRANT, 'usd': -1}, {**GRANT, 'requests': '5'}, {**GRANT, 'authorization': ''}):
            with self.subTest(grant), override_settings(AGENT_MVP_BUDGET=grant), self.assertRaises(ProofError):
                self.spend(provider)
        self.assertEqual((provider.calls, AgentSpend.objects.count()), (0, 0))

    def test_worker_without_live_permission_makes_no_call(self):
        process_one()
        self.run_row.refresh_from_db()
        self.assertEqual((self.run_row.status, self.run_row.error), ('failed', 'agent_live_disabled'))

    @override_settings(AGENT_MVP_BUDGET=GRANT)
    def test_accounting_and_request_limit(self):
        provider = Provider()
        for _ in range(3):
            self.spend(provider)
        self.assertEqual(usage()['cost'], 3 * (100 * 330 + 50 * 710))
        with self.assertRaisesRegex(ProofError, 'budget_requests'):
            self.spend(provider)
        self.assertEqual(provider.calls, 3)

    @override_settings(AGENT_MVP_BUDGET={**GRANT, 'usd': 0.002})
    def test_cost_ceiling_is_checked_before_the_call(self):
        provider = Provider(ProviderError('provider_network'))
        with self.assertRaises(ProviderError):
            self.spend(provider)
        self.assertEqual(AgentSpend.objects.get().status, 'unknown')
        with self.assertRaisesRegex(ProofError, 'budget_cost'):  # Unknown usage keeps its full reservation.
            self.spend(provider)
        self.assertEqual(provider.calls, 1)

    @override_settings(AGENT_MVP_BUDGET=GRANT)
    def test_changed_prices_and_expired_deadline_stop_before_the_call(self):
        provider = Provider()
        with self.assertRaisesRegex(ProofError, 'budget_pricing_changed'):
            self.spend(provider, MvpBudget(self.run_row, POLICIES['path_plan'], pricing_verifier=lambda model: (1, 1, 1)))
        with self.assertRaisesRegex(ProofError, 'proof_timeout'):
            MvpBudget(self.run_row, POLICIES['path_plan']).complete(provider, [], [], max_output=10, wall_deadline=time.monotonic() - 1)
        self.assertEqual(provider.calls, 0)

    @override_settings(AGENT_MVP_BUDGET=GRANT)
    def test_lesson_retries_once_and_keeps_uncertain_spend(self):
        for task_name, succeeds in [('path_unit', True), ('course_unit', False)]:
            with self.subTest(task=task_name), override_settings(AGENT_MVP_BUDGET={**GRANT, 'authorization': task_name}):
                policy = POLICIES[task_name]
                task = SimpleNamespace(policy=policy, definitions=[])
                budget = MvpBudget(self.run_row, policy, pricing_verifier=lambda model: PRICES[model])
                error = ProviderError('provider_network', retry_after=0.01)
                provider = Provider()
                provider.complete = Mock(side_effect=[error, provider.outcome if succeeds else error])
                args = (task, provider, budget, [], lambda *args: None, lambda: False, time.monotonic() + 60)
                if succeeds:
                    self.assertEqual(_request(*args), provider.outcome)
                else:
                    with self.assertRaisesRegex(ProviderError, 'provider_network'):
                        _request(*args)
                rows = AgentSpend.objects.filter(authorization=task_name).order_by('pk')
                self.assertEqual(list(rows.values_list('status', flat=True)), ['unknown', 'accounted' if succeeds else 'unknown'])
                self.assertGreater(usage()['uncertain'], 0)
                self.assertEqual(provider.complete.call_count, 2)

    @override_settings(AGENT_MVP_BUDGET=GRANT)
    def test_rate_limit_is_waited_out_within_bounds(self):
        answers = [ProviderError('provider_rate_limited', http_status=429, retry_after=0.01), Completion('ok', (), 'stop', 1, 1)]
        budget = SimpleNamespace(complete=lambda *a, **k: (_ for _ in ()).throw(answers.pop(0)) if len(answers) == 2 else answers.pop(0))
        events = []
        task = SimpleNamespace(policy=POLICIES['path_plan'], definitions=[])
        result = _request(task, None, budget, [], lambda kind, data: events.append(kind), lambda: False, time.monotonic() + 60)
        self.assertEqual((result.content, events), ('ok', ['model.waiting']))
