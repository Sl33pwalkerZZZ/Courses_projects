"""MVP additions to the Groq adapter: token pacing and required tool calls. No network."""
import json
import unittest
from io import BytesIO
from unittest.mock import Mock, patch

from agent_core.policy import POLICIES
from agent_core.providers import groq
from agent_core.providers.base import ProviderError

TOOLS = [{'type': 'function', 'function': {'name': 'submit_unit', 'parameters': {}}}]


def reply(reason='stop', headers=None):
    body = BytesIO(json.dumps({'choices': [{'finish_reason': reason, 'message': {
        'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'c1', 'type': 'function',
                                                              'function': {'name': 'submit_unit', 'arguments': '{}'}}]}}],
        'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15}}).encode())
    body.headers = headers or {}
    return body


class GroqMvpTests(unittest.TestCase):
    def setUp(self):
        self.clock = 1000.0
        for target in (patch.dict(groq.WINDOWS, clear=True), patch.object(groq.time, 'monotonic', lambda: self.clock)):
            target.start(); self.addCleanup(target.stop)

    def provider(self, response, policy=POLICIES['path_unit']):
        return groq.GroqProvider(api_key='synthetic-key', transport=Mock(return_value=response), policy=policy)

    def test_required_tool_is_sent_and_its_stop_reason_accepted(self):
        provider = self.provider(reply())
        answer = provider.complete([], TOOLS, max_output=100, must_call='submit_unit')
        sent = json.loads(provider._transport.call_args.args[0].data)
        self.assertEqual(sent['tool_choice'], {'type': 'function', 'function': {'name': 'submit_unit'}})
        self.assertEqual((answer.finish_reason, answer.calls[0].name), ('tool_calls', 'submit_unit'))
        with self.assertRaises(ProviderError):  # Without a requirement the strict A1 contract stays.
            self.provider(reply()).complete([], TOOLS, max_output=100)

    def test_waits_only_for_the_missing_part_of_the_minute_allowance(self):
        headers = {'x-ratelimit-limit-tokens': '8000', 'x-ratelimit-remaining-tokens': '1000'}
        provider = self.provider(reply('tool_calls', headers))
        self.assertEqual(provider.pause([], TOOLS, 3500), 0)  # Nothing is known before the first answer.
        provider.complete([], TOOLS, max_output=100)
        later = self.provider(reply())  # The next run shares the window of the same model.
        self.assertTrue(18 < later.pause([], TOOLS, 3500) < 22)
        self.clock += 30
        self.assertEqual(later.pause([], TOOLS, 3500), 0)
        with patch.object(later, 'payload', return_value=b'x' * 40000):
            self.assertEqual(later.pause([], TOOLS, 3500), 0)  # Larger than the limit: waiting cannot help.

    def test_unreadable_headers_disable_pacing(self):
        provider = self.provider(reply('tool_calls', {'x-ratelimit-limit-tokens': 'many'}))
        provider.complete([], TOOLS, max_output=100)
        self.assertEqual(provider.pause([], TOOLS, 3500), 0)
