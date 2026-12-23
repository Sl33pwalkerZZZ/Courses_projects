"""Offline provider/proof regressions. No network, Django settings, ORM or real accounts."""
from io import BytesIO
from http.client import IncompleteRead
import json
import socket
import ssl
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from agent_core.providers.base import Completion, ProviderError, ToolCall
from agent_core.providers.groq import GroqProvider, NoRedirectHandler, parse_completion
from agent_core.feasibility import ProofError, TOOLS, execute_tool, run_proof
from agent_core.live_budget import LiveBudget


def response(*, calls=None, content='Synthetic answer', finish=None, usage=None):
    return {'choices': [{'message': {'role': 'assistant', 'content': content,
                                     'tool_calls': calls or [], 'reasoning': 'never persist this'},
                         'finish_reason': finish or ('tool_calls' if calls else 'stop')}],
            'usage': usage or {'prompt_tokens': 80, 'completion_tokens': 20,
                              'total_tokens': 100, 'completion_tokens_details': {'reasoning_tokens': 5}}}


def call(name='search_demo_courses', arguments=None, identifier='call_1'):
    return {'id': identifier, 'type': 'function', 'function': {'name': name,
            'arguments': json.dumps(arguments or {'query': 'image', 'limit': 1})}}


class AdapterTests(unittest.TestCase):
    def test_text_usage_and_reasoning_not_exposed(self):
        result = parse_completion(response())
        self.assertEqual((result.input_tokens, result.output_tokens), (80, 20))
        self.assertEqual(result.assistant_message(), {'role': 'assistant', 'content': 'Synthetic answer'})
        self.assertNotIn('reasoning', repr(result))

    def test_tools_correlate_including_multiple_protocol_calls(self):
        result = parse_completion(response(calls=[call(), call(identifier='call_2')], content=None))
        self.assertEqual([c.id for c in result.calls], ['call_1', 'call_2'])
        self.assertEqual(result.assistant_message()['tool_calls'][1]['id'], 'call_2')

    def test_malformed_and_duplicate_arguments(self):
        for raw in ['[]', 'null', '{', '{"limit":1,"limit":2}', '{"x":NaN}']:
            with self.subTest(raw=raw), self.assertRaisesRegex(ProviderError, 'provider_protocol'):
                c = call(); c['function']['arguments'] = raw
                parse_completion(response(calls=[c], content=None))

    def test_invalid_structures_and_usage(self):
        variants = [None, {}, {'choices': []}, response(usage={'prompt_tokens': True,
                    'completion_tokens': 2, 'total_tokens': 3})]
        for field in ['prompt_tokens', 'completion_tokens', 'total_tokens']:
            data = response(); del data['usage'][field]; variants.append(data)
        data = response(); data['usage']['total_tokens'] = 101; variants.append(data)
        data = response(); data['usage']['completion_tokens_details']['reasoning_tokens'] = 21; variants.append(data)
        data = response(calls=[call(), call()], content=None); variants.append(data)
        data = response(); data['choices'][0]['message']['role'] = 'user'; variants.append(data)
        data = response(); data['choices'][0]['message']['tool_calls'] = {}; variants.append(data)
        data = response(); data['choices'][0]['finish_reason'] = 'tool_calls'; variants.append(data)
        for data in variants:
            with self.subTest(data=data), self.assertRaises(ProviderError):
                parse_completion(data)

    def test_request_contract_without_sdk_or_built_in_tools(self):
        transport = Mock(return_value=BytesIO(json.dumps(response()).encode()))
        provider = GroqProvider(api_key='synthetic-key', transport=transport)
        provider.complete([{'role': 'user', 'content': 'Synthetic'}], TOOLS, max_output=400)
        request = transport.call_args.args[0]; body = json.loads(request.data)
        self.assertEqual(body['max_completion_tokens'], 400)
        self.assertEqual(body['tool_choice'], 'auto')
        self.assertFalse(body['parallel_tool_calls']); self.assertFalse(body['include_reasoning'])
        self.assertEqual(transport.call_count, 1)
        self.assertEqual(transport.call_args.kwargs['timeout'], 20)
        self.assertEqual(body['service_tier'], 'on_demand')
        self.assertFalse(provider.capabilities['vision'])

    def test_errors_are_typed_and_sanitized_without_retries(self):
        cases = [(HTTPError('https://example.test', s, 'secret raw message', {}, None), code)
                 for s, code in [(401, 'provider_auth'), (403, 'provider_denied'),
                                 (404, 'provider_model_unavailable'), (429, 'provider_rate_limited'),
                                 (500, 'provider_http')]]
        cases += [(TimeoutError('secret raw'), 'provider_timeout'),
                  (URLError('secret raw'), 'provider_network')]
        for error, code in cases:
            transport = Mock(side_effect=error)
            with self.subTest(code=code), self.assertRaisesRegex(ProviderError, '^'+code+'$'):
                GroqProvider(api_key='synthetic-key', transport=transport).complete([], [], max_output=10)
            self.assertEqual(transport.call_count, 1)

    def test_only_transient_network_failures_suggest_a_retry(self):
        for error, delay in ((ConnectionResetError(), 2), (URLError(BrokenPipeError()), 2),
                             (IncompleteRead(b''), 2), (URLError(socket.gaierror(socket.EAI_AGAIN, 'dns')), 2),
                             (URLError(ssl.SSLCertVerificationError()), None), (URLError('bad proxy'), None)):
            provider = GroqProvider(api_key='synthetic-key', transport=Mock(side_effect=error))
            with self.subTest(error=error), self.assertRaisesRegex(ProviderError, '^provider_network$') as caught:
                provider.complete([], [])
            self.assertEqual(caught.exception.retry_after, delay)

    def test_malformed_and_oversized_body(self):
        for raw in [b'no json', b'{}', b'x' * 100001, b'{"choices":[],"choices":[]}']:
            with self.subTest(raw=raw[:20]), self.assertRaises(ProviderError):
                GroqProvider(api_key='synthetic-key', transport=Mock(return_value=BytesIO(raw))).complete([], [])

    def test_output_usage_cap(self):
        with self.assertRaisesRegex(ProviderError, 'provider_usage_inconsistent'):
            GroqProvider(api_key='synthetic-key', transport=Mock(
                return_value=BytesIO(json.dumps(response()).encode()))).complete([], [], max_output=10)

    def test_key_model_timeout_and_limits(self):
        for key in ['', None, ' ']:
            with self.assertRaisesRegex(ProviderError, 'provider_not_configured'):
                GroqProvider(api_key=key)
        with self.assertRaisesRegex(ProviderError, 'provider_model_not_approved'):
            GroqProvider(api_key='synthetic-key', model='unapproved-model')
        with self.assertRaises(ValueError):
            GroqProvider(api_key='synthetic-key', timeout=100)
        for limit in [0, 601, True]:
            with self.assertRaises(ProviderError):
                GroqProvider(api_key='synthetic-key').payload([], [], limit)
        with self.assertRaises(ProviderError):
            GroqProvider(api_key='synthetic-key').payload([], [{'type': 'browser_search'}], 20)

    def test_redirect_never_forwards_credentials(self):
        self.assertIsNone(NoRedirectHandler().redirect_request(None, None, 302, '', {}, 'https://other.test'))


class SyntheticTests(unittest.TestCase):
    def test_valid_tools_and_linked_dataset(self):
        result = execute_tool('search_demo_courses', {'query': 'image', 'limit': 1})
        self.assertEqual(result[0]['lesson_id'], 'demo-21')
        self.assertIn('seven amber tiles', execute_tool('read_demo_lesson', {'lesson_id': result[0]['lesson_id']})['text'])
        self.assertEqual(execute_tool('get_demo_goal_context', {'goal': 'video'})['course_id'], 'demo-video')
        self.assertEqual(execute_tool('search_demo_courses', {'query': 'missing', 'limit': 1}), [])

    def test_unknown_and_invalid_arguments(self):
        cases = [('unknown', {}), ('search_demo_courses', {'query': 'image', 'limit': True}),
                 ('search_demo_courses', {'query': '', 'limit': 1}),
                 ('search_demo_courses', {'query': 'x'*121, 'limit': 1}),
                 ('search_demo_courses', {'query': 'image', 'limit': 4}),
                 ('search_demo_courses', {'query': 'image', 'limit': 1, 'user_id': 9}),
                 ('read_demo_lesson', {'lesson_id': 'actual-lesson'}),
                 ('read_demo_lesson', {'lesson_id': []}),
                 ('get_demo_goal_context', {'goal': 'unknown'}), ('read_demo_lesson', [])]
        for name, args in cases:
            with self.subTest(name=name, args=args), self.assertRaises(ProofError):
                execute_tool(name, args)

    def run_sequence(self, scenario, completions, clock=lambda: 0):
        budget = Mock(); budget.complete.side_effect = completions
        return run_proof(Mock(), scenario, budget=budget, clock=clock), budget

    def test_real_loop_shape_with_mocked_decisions_and_correlated_results(self):
        completions = [parse_completion(response(calls=[call()], content=None)),
                       parse_completion(response(calls=[call('read_demo_lesson', {'lesson_id': 'demo-21'}, 'call_2')], content=None)),
                       parse_completion(response(content='Seven amber tiles.'))]
        result, budget = self.run_sequence('catalog', completions)
        self.assertEqual([e['name'] for e in result['events'] if e['type']=='tool.completed'],
                         ['search_demo_courses', 'read_demo_lesson'])
        messages = budget.complete.call_args.args[1]
        results = [m for m in messages if m['role']=='tool']
        self.assertEqual([m['tool_call_id'] for m in results], ['call_1', 'call_2'])
        self.assertIn('seven amber tiles', results[-1]['content'])
        self.assertEqual(budget.tool.call_count, 2)

    def test_different_goal_sequence_and_no_tool(self):
        result, _ = self.run_sequence('goal', [parse_completion(response(calls=[
            call('get_demo_goal_context', {'goal': 'video'})], content=None)), parse_completion(response())])
        self.assertEqual([e['name'] for e in result['events'] if e['type']=='tool.completed'], ['get_demo_goal_context'])
        result, budget = self.run_sequence('greeting', [parse_completion(response(content='Hello'))])
        self.assertEqual(result['answer'], 'Hello'); budget.tool.assert_not_called()

    def test_repeated_call_and_iteration_limit(self):
        with self.assertRaisesRegex(ProofError, 'tool_repeated'):
            self.run_sequence('catalog', [parse_completion(response(calls=[call()], content=None))]*2)
        sequence = [parse_completion(response(calls=[call('read_demo_lesson', {'lesson_id': ident}, f'c_{i}')], content=None))
                    for i, ident in enumerate(['demo-11','demo-21','demo-31'])]
        with self.assertRaisesRegex(ProofError, 'proof_iteration_limit'):
            self.run_sequence('catalog', sequence)

    def test_timeout_unknown_scenario_and_truncation(self):
        ticks = iter([0, 61])
        with self.assertRaisesRegex(ProofError, 'proof_timeout'):
            self.run_sequence('catalog', [], clock=lambda: next(ticks))
        with self.assertRaisesRegex(ProofError, 'scenario_unknown'):
            self.run_sequence('unknown', [])
        with self.assertRaisesRegex(ProofError, 'proof_truncated'):
            self.run_sequence('greeting', [parse_completion(response(finish='length'))])


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'usage.json'
        self.provider = GroqProvider(api_key='synthetic-key', transport=Mock(
            return_value=BytesIO(json.dumps(response()).encode())))
        self.verified = Mock(return_value=(131072,170,360))

    def budget(self):
        return LiveBudget(self.path, pricing_verifier=self.verified)

    def test_durable_before_transport_and_reconciles_full_context_reservation(self):
        def transport(*args, **kwargs):
            state=json.loads(self.path.read_text())
            self.assertTrue(state['pending']); self.assertEqual(state['requests'],1)
            row=state['reservations'][-1]
            self.assertEqual(row['input_bound'],131072)
            self.assertEqual(row['cost_bound_nanodollars'],22498240)
            self.assertEqual(self.verified.call_count,1)
            return BytesIO(json.dumps(response()).encode())
        self.provider._transport=transport
        self.budget().complete(self.provider,[],TOOLS,max_output=600)
        state=self.budget().state
        self.assertFalse(state['pending']);self.assertEqual(state['input'],80)
        self.assertEqual(state['output'],20);self.assertEqual(state['cost'],80*170+20*360)

    def test_request_output_money_caps_before_network(self):
        from agent_core.live_budget import LIMITS
        for name,limit in [('requests',0),('output',599),('cost',1)]:
            with self.subTest(name=name), patch.dict(LIMITS,{name:limit}):
                with self.assertRaisesRegex(ProofError,'budget_'+name):
                    self.budget().complete(self.provider,[],TOOLS,max_output=600)
        self.provider._transport.assert_not_called()

    def test_removed_input_limit_does_not_block_full_context_reservation(self):
        self.provider.complete=Mock(return_value=Completion('Answer',(), 'stop',20000,10))
        self.budget().complete(self.provider,[],TOOLS,max_output=600)
        self.assertEqual(self.budget().state['input'],20000)

    def test_stale_objects_reload_locked_state(self):
        first=self.budget();second=self.budget()
        first.tool();second.tool()
        self.assertEqual(self.budget().state['tools'],2)

    def test_uncertain_failure_blocks_restart_no_retry_and_keeps_exposure(self):
        self.provider._transport=Mock(side_effect=TimeoutError())
        with self.assertRaises(ProviderError):
            self.budget().complete(self.provider,[],TOOLS,max_output=600)
        with self.assertRaisesRegex(ProofError,'budget_usage_uncertain'):self.budget()
        state=json.loads(self.path.read_text())
        self.assertEqual(state['reservations'][0]['cost_bound_nanodollars'],22498240)
        self.assertEqual(self.provider._transport.call_count,1)

    def test_missing_usage_and_oversized_usage_block_future_calls(self):
        self.provider.complete=Mock(return_value=Completion('Answer',(), 'stop',131073,10))
        with self.assertRaisesRegex(ProofError,'budget_usage_inconsistent'):
            self.budget().complete(self.provider,[],TOOLS,max_output=600)
        with self.assertRaisesRegex(ProofError,'budget_usage_uncertain'):self.budget()

    def test_missing_or_changed_pricing_does_not_reserve(self):
        for verifier in [None, lambda:(131072,171,360)]:
            with self.assertRaisesRegex(ProofError,'budget_pricing_'):
                LiveBudget(self.path,pricing_verifier=verifier).complete(self.provider,[],TOOLS,max_output=600)
        self.assertEqual(self.budget().state['requests'],0)
        self.provider._transport.assert_not_called()

    def test_corruption_and_missing_ledger_fail_closed(self):
        self.budget()
        for raw in ['{}','no JSON','{"policy_version":2,"policy_version":2}']:
            self.path.write_text(raw)
            with self.assertRaisesRegex(ProofError,'budget_state_invalid'):self.budget()
        self.path.unlink()  # only this test-owned temporary file
        with self.assertRaisesRegex(ProofError,'budget_ledger_missing'):self.budget()

    def test_tools_and_context_limits(self):
        budget=self.budget()
        for _ in range(12):budget.tool()
        with self.assertRaisesRegex(ProofError,'budget_tools'):budget.tool()
        with self.assertRaisesRegex(ProofError,'budget_context_unbounded'):
            budget.complete(self.provider,[],[],max_output=600)
        with self.assertRaisesRegex(ProofError,'budget_context_limit'):
            budget.complete(self.provider,[{'role':'user','content':'x'*9000}],TOOLS,max_output=600)

    def test_real_cross_process_lock(self):
        import subprocess,sys
        code=("from agent_core.live_budget import LiveBudget; "
              "from agent_core.feasibility import ProofError\n"
              "import sys\ntry: LiveBudget(sys.argv[1])\n"
              "except ProofError as e: print(str(e))\n")
        with self.budget()._locked():
            run=subprocess.run([sys.executable,'-B','-c',code,str(self.path)],capture_output=True,text=True,timeout=5)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(run.stdout.strip(),'budget_busy')
        self.assertEqual(self.budget().state['requests'],0)

    def test_late_final_answer_not_accepted(self):
        ticks=iter([0,0,61]);budget=Mock()
        budget.complete.return_value=Completion('Late',(), 'stop',10,10)
        with self.assertRaisesRegex(ProofError,'proof_timeout'):
            run_proof(Mock(),'greeting',budget=budget,clock=lambda:next(ticks))


class RejectionSettlementTests(unittest.TestCase):
    def test_recorded_403_retains_ceiling_not_zero_and_never_repeats(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'A1_LIVE_USAGE.json';evidence=Path(d)/'A1_LIVE_catalog.json'
            fixtures=Path(__file__).parent/'fixtures'
            shutil.copyfile(fixtures/'legacy_usage.json',path)
            shutil.copyfile(fixtures/'legacy_denial.json',evidence)
            original=evidence.read_bytes()
            settled=LiveBudget.recover_owner_acknowledged_first_403(d)
            self.assertEqual((settled['requests'],settled['output'],settled['cost']),(1,600,22498240))
            self.assertFalse(settled['pending']);self.assertFalse(settled['reservations'][0]['actual_usage_known'])
            self.assertEqual(evidence.read_bytes(),original)
            self.assertEqual(LiveBudget(path).state['reservations'][0]['status'],'rejected_reserved')
            snapshot=path.read_bytes()
            with self.assertRaisesRegex(ProofError,'budget_legacy_recovery_mismatch'):
                LiveBudget.recover_owner_acknowledged_first_403(d)
            self.assertEqual(path.read_bytes(),snapshot)

    def test_timeout_or_wrong_http_evidence_cannot_clear_pending(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'A1_LIVE_USAGE.json';evidence=Path(d)/'A1_LIVE_catalog.json'
            provider=GroqProvider(api_key='synthetic-key',transport=Mock(side_effect=TimeoutError()))
            with self.assertRaises(ProviderError):
                LiveBudget(path,pricing_verifier=lambda:(131072,170,360)).complete(provider,[],TOOLS,max_output=600)
            for status,code in [(None,'provider_timeout'),(401,'provider_auth'),(403,'provider_protocol')]:
                evidence.write_text(json.dumps({'status':'failed','http_status':status,'error_code':code,
                    'synthetic_only':True}))
                with self.assertRaisesRegex(ProofError,'budget_legacy_recovery_mismatch'):
                    LiveBudget.recover_owner_acknowledged_first_403(d)
                self.assertTrue(json.loads(path.read_text())['pending'])
