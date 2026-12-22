"""Bounded, non-streaming Groq adapter; no SDK, retries, built-in tools or logging."""
import json
import re
import socket
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request

from .base import Completion, ProviderError, ToolCall
from .deadline import request_deadline

ENDPOINT = 'https://api.groq.com/openai/v1/chat/completions'
MODEL = 'openai/gpt-oss-20b'
MAX_RESPONSE_BYTES = 100000
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_-]{0,63}\Z')


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('constant')))


def parse_completion(data):
    try:
        if not isinstance(data, dict) or len(data['choices']) != 1:
            raise ValueError()
        choice = data['choices'][0]
        message = choice['message']
        if message.get('role') != 'assistant':
            raise ValueError()
        content = message.get('content')
        if content is not None and (not isinstance(content, str) or len(content) > 16000):
            raise ValueError()
        raw_calls = message.get('tool_calls')
        if raw_calls is None:
            raw_calls = []
        if not isinstance(raw_calls, list) or len(raw_calls) > 6:
            raise ValueError()
        calls = []
        for raw in raw_calls:
            function = raw['function']
            identifier, name = raw['id'], function['name']
            if (raw['type'] != 'function' or not isinstance(identifier, str)
                    or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', identifier)
                    or not isinstance(name, str) or not NAME.fullmatch(name)
                    or not isinstance(function['arguments'], str)
                    or len(function['arguments']) > 4000):
                raise ValueError()
            arguments = strict_json(function['arguments'])
            if not isinstance(arguments, dict):
                raise ValueError()
            calls.append(ToolCall(identifier, name, arguments))
        if len({c.id for c in calls}) != len(calls):
            raise ValueError()
        reason = choice['finish_reason']
        if reason not in {'stop', 'tool_calls', 'length'}:
            raise ValueError()
        if bool(calls) != (reason == 'tool_calls') or (not calls and not content):
            raise ValueError()
        usage = data['usage']
        inp, out = usage['prompt_tokens'], usage['completion_tokens']
        if any(type(n) is not int or n < 0 for n in (inp, out)):
            raise ValueError()
        if usage.get('total_tokens') != inp + out:
            raise ValueError()
        details = usage.get('completion_tokens_details') or {}
        reasoning = details.get('reasoning_tokens', 0)
        if type(reasoning) is not int or reasoning < 0 or reasoning > out:
            raise ValueError()
        return Completion(content, tuple(calls), reason, inp, out)
    except (KeyError, TypeError, ValueError, RecursionError, AttributeError):
        raise ProviderError('provider_protocol') from None


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward Authorization to an unexpected origin.
        return None


class GroqProvider:
    capabilities = {'tools': True, 'parallel_tools': False, 'vision': False,
                    'usage': True, 'streaming': False}

    def __init__(self, *, api_key, model=MODEL, timeout=20, transport=None):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ProviderError('provider_not_configured')
        if model != MODEL:
            raise ProviderError('provider_model_not_approved')
        if not 0 < timeout <= 25:
            raise ValueError('timeout')
        self._key, self.model, self.timeout = api_key, model, timeout
        if transport is None:
            from urllib.request import build_opener
            transport = build_opener(NoRedirectHandler()).open
        self._transport = transport

    def payload(self, messages, tools, max_output):
        if type(max_output) is not int or not 1 <= max_output <= 600:
            raise ProviderError('provider_output_limit')
        payload = {'model': self.model, 'messages': messages,
                   'max_completion_tokens': max_output, 'include_reasoning': False,
                   'reasoning_effort': 'low', 'temperature': 0,
                   'stream': False, 'service_tier': 'on_demand'}
        if tools:
            if any(t.get('type') != 'function' for t in tools):
                raise ProviderError('provider_tool_type')
            payload.update(tools=tools, tool_choice='auto', parallel_tool_calls=False)
        return json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8')

    def complete(self, messages, tools, *, max_output=600):
        body = self.payload(messages, tools, max_output)
        if len(body) > 24000:
            raise ProviderError('provider_context_limit')
        request = Request(ENDPOINT, data=body, headers={
            'Authorization': 'Bearer ' + self._key, 'Content-Type': 'application/json',
            'User-Agent': 'AI-Courses-A1/1.0',
        }, method='POST')
        try:
            with request_deadline(self.timeout):
                with self._transport(request, timeout=self.timeout) as response:
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ProviderError('provider_response_limit')
            result = parse_completion(strict_json(raw))
            if result.output_tokens > max_output:
                raise ProviderError('provider_usage_inconsistent')
            return result
        except HTTPError as error:
            code = {401: 'provider_auth', 403: 'provider_denied',
                    404: 'provider_model_unavailable', 429: 'provider_rate_limited'}.get(
                        error.code, 'provider_http')
            error.close()
            raise ProviderError(code, http_status=error.code) from None
        except (TimeoutError, socket.timeout):
            raise ProviderError('provider_timeout') from None
        except (URLError, OSError):
            raise ProviderError('provider_network') from None
        except (ValueError, UnicodeError, RecursionError):
            raise ProviderError('provider_protocol') from None
