"""OpenAI adapter for generation and the routing that keeps chats on Groq. No network."""
import json
import os
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from django.test import SimpleTestCase, override_settings

from agent_core import worker
from agent_core.feasibility import ProofError
from agent_core.policy import POLICIES
from agent_core.providers.base import ProviderError
from agent_core.providers.groq import GroqProvider
from agent_core.providers.openai import OpenAIProvider
from agent_core.providers.pricing import verify_pricing
from .test_groq import TOOLS, reply

PAGE = (b'Model ID: `gpt-4.1-mini`\n- 1,047,576 context window\n| Input | $0.4 | 1M tokens |\n'
        b'| Cached input | $0.1 | 1M tokens |\n| Output | $1.6 | 1M tokens |')


class OpenAIAdapterTests(unittest.TestCase):
    def provider(self, transport):
        return OpenAIProvider(api_key='synthetic-openai', policy=POLICIES['path_unit'], transport=transport)

    def test_request_goes_to_openai_without_groq_options(self):
        provider = self.provider(Mock(return_value=reply()))
        answer = provider.complete([], TOOLS, max_output=100, must_call='submit_unit')
        request = provider._transport.call_args.args[0]
        sent = json.loads(request.data)
        self.assertEqual(request.full_url, 'https://api.openai.com/v1/chat/completions')
        self.assertEqual(request.get_header('Authorization'), 'Bearer synthetic-openai')
        self.assertEqual((sent['model'], sent['store'], sent['reasoning_effort']), ('gpt-5.4', False, 'none'))
        self.assertFalse({'include_reasoning', 'service_tier'} & set(sent))
        old = OpenAIProvider(api_key='k', policy=POLICIES['path_unit'], model='gpt-4.1-mini')
        self.assertNotIn('reasoning_effort', json.loads(old.payload([], TOOLS, 100)))  # It rejects the option.
        self.assertEqual(answer.calls[0].name, 'submit_unit')

    def test_empty_balance_is_not_a_rate_limit(self):
        for body, code in ((b'{"error": {"code": "insufficient_quota"}}', 'provider_quota'),
                           (b'{"error": {"code": "rate_limit_exceeded"}}', 'provider_rate_limited'), (b'<html>', 'provider_rate_limited')):
            error = HTTPError('https://api.openai.com', 429, 'x', {'retry-after': '3'}, BytesIO(body))
            with self.subTest(code), self.assertRaises(ProviderError) as caught:
                self.provider(Mock(side_effect=error)).complete([], TOOLS, max_output=100)
            self.assertEqual((caught.exception.code, caught.exception.retry_after),
                             (code, None if code == 'provider_quota' else 4))

    def test_a_long_cyrillic_lesson_fits_but_groq_keeps_its_limits(self):
        policy = POLICIES['path_unit']
        text = 'я' * 24000  # About 8000 tokens; escaped by the server it takes 6 bytes per letter.
        body = json.dumps({'choices': [{'message': {'role': 'assistant', 'content': None, 'tool_calls': [
            {'id': 'c1', 'type': 'function', 'function': {'name': 'submit_unit', 'arguments': json.dumps({'text': text}, ensure_ascii=False)}}]},
            'finish_reason': 'tool_calls'}], 'usage': {'prompt_tokens': 10, 'completion_tokens': 8000, 'total_tokens': 8010}})
        self.assertGreater(len(body), 100000)
        provider = self.provider(Mock(return_value=BytesIO(body.encode())))
        self.assertEqual(provider.complete([], TOOLS, max_output=policy.max_output).calls[0].arguments['text'], text)
        self.assertGreater(provider.max_body, policy.context_bytes)
        self.assertEqual(GroqProvider(api_key='k', model='openai/gpt-oss-120b', policy=policy).max_output, 3500)

    def test_only_the_approved_model(self):
        with self.assertRaises(ProviderError):
            OpenAIProvider(api_key='k', policy=POLICIES['path_unit'], model='openai/gpt-oss-120b')

    def test_price_page_is_checked_without_the_key(self):
        transport = Mock(return_value=BytesIO(PAGE))
        self.assertEqual(verify_pricing(transport, model='gpt-4.1-mini'), (1047576, 400, 1600))
        self.assertNotIn('Authorization', transport.call_args.args[0].headers)
        for changed in (PAGE.replace(b'$0.4', b'$0.45'), PAGE.replace(b'$1.6', b'$2')):
            with self.assertRaisesRegex(ProofError, 'budget_pricing_unverified'):
                verify_pricing(Mock(return_value=BytesIO(changed)), model='gpt-4.1-mini')


@override_settings(AGENT_LIVE_ENABLED=True, AGENT_MVP_BUDGET={'authorization': 'synthetic', 'usd': 1, 'requests': 3})
class RoutingTests(SimpleTestCase):
    def pick(self, task):
        keys = {'GROQ_API_KEY': 'synthetic-groq', 'OPENAI_API_KEY': 'synthetic-openai', 'GROQ_MODEL': 'openai/gpt-oss-20b'}
        with patch.dict(os.environ, keys):
            provider, _ = worker.live_provider(SimpleNamespace(task=task))
        return provider.endpoint.split('/')[2], provider.model, provider._key

    def test_generation_uses_openai_and_chats_stay_on_groq(self):
        for task in ('path_plan', 'path_unit', 'course_plan', 'course_unit'):
            self.assertEqual(self.pick(task), ('api.openai.com', 'gpt-5.4', 'synthetic-openai'))
        self.assertEqual(self.pick('chat'), ('api.groq.com', 'openai/gpt-oss-20b', 'synthetic-groq'))
        self.assertEqual(self.pick('tutor_help'), ('api.groq.com', 'openai/gpt-oss-120b', 'synthetic-groq'))
        with override_settings(AGENT_GENERATION_MODEL='openai/gpt-oss-120b'):
            self.assertEqual(self.pick('path_unit')[0], 'api.groq.com')
