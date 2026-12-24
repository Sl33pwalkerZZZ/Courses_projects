"""Bounded, non-streaming Groq adapter; no SDK, retries, built-in tools or logging."""
import errno
from http.client import IncompleteRead
import json
import re
import socket
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request

from .base import Completion, ProviderError, ToolCall
from .deadline import request_deadline

ENDPOINT = 'https://api.groq.com/openai/v1/chat/completions'
MODEL = 'openai/gpt-oss-20b'
MVP_MODELS = (MODEL, 'openai/gpt-oss-120b')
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


def parse_completion(data, *, max_arguments=4000, forced=False):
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
                    or len(function['arguments']) > max_arguments):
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
        if forced and calls and reason == 'stop':
            reason = 'tool_calls'  # A named tool_choice may be reported as an ordinary stop.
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


def retry_after(headers):
    try:
        seconds = float(headers.get('retry-after'))
        return seconds + 1 if 0 <= seconds <= 90 else None
    except (AttributeError, TypeError, ValueError):
        return None


class TokenWindow:
    """Last token allowance reported by the provider, so that requests wait instead of being refused."""
    def __init__(self):
        self.limit = self.remaining = self.seen = None

    def update(self, headers):
        try:
            limit = int(headers.get('x-ratelimit-limit-tokens'))
            remaining = int(headers.get('x-ratelimit-remaining-tokens'))
        except (AttributeError, TypeError, ValueError):
            return
        if limit > 0:
            self.limit, self.remaining, self.seen = limit, min(limit, max(0, remaining)), time.monotonic()

    def pause(self, need):
        if self.limit is None or need > self.limit:
            return 0  # Unknown, or waiting cannot help: the provider decides.
        rate = self.limit / 60
        missing = need - self.remaining - rate * (time.monotonic() - self.seen)
        return missing / rate + 1 if missing > 0 else 0


WINDOWS = {}  # Per model; one worker process owns every request.


class GroqProvider:
    label = 'live'
    endpoint = ENDPOINT
    mvp_models = MVP_MODELS
    # Bounds of an MVP request; Groq also counts the whole output limit against its per-minute allowance.
    output_limit, body_limit, response_limit, timeout_limit = 3500, 48000, MAX_RESPONSE_BYTES, 60
    context_limit = 24000
    extras = {'include_reasoning': False, 'reasoning_effort': 'low', 'service_tier': 'on_demand'}
    capabilities = {'tools': True, 'parallel_tools': False, 'vision': False,
                    'usage': True, 'streaming': False}

    def __init__(self, *, api_key, model=MODEL, timeout=20, transport=None, policy=None):
        # policy: an MVP RunPolicy with larger, still bounded structured tool arguments.
        self.max_output, self.max_body, self.max_arguments = 600, 24000, 4000
        if policy is not None:
            self.max_output, self.max_body, self.max_arguments = min(policy.max_output, self.output_limit), self.body_limit, 40000
        if not isinstance(api_key, str) or not api_key.strip():
            raise ProviderError('provider_not_configured')
        if model not in ((MODEL,) if policy is None else self.mvp_models):
            raise ProviderError('provider_model_not_approved')
        if not 0 < timeout <= (25 if policy is None else self.timeout_limit):
            raise ValueError('timeout')
        self._key, self.model, self.timeout = api_key, model, timeout
        if transport is None:
            from urllib.request import build_opener
            transport = build_opener(NoRedirectHandler()).open
        self._transport = transport
        self.window = WINDOWS.setdefault(model, TokenWindow()) if policy is not None else TokenWindow()

    def pause(self, messages, tools, max_output):
        """Seconds to wait before the request fits the per-minute token allowance."""
        # The whole output limit is counted in advance; ~4 payload bytes per input token was measured.
        return self.window.pause(len(self.payload(messages, tools, max_output)) // 4 + max_output)

    def payload(self, messages, tools, max_output, must_call=None):
        if type(max_output) is not int or not 1 <= max_output <= self.max_output:
            raise ProviderError('provider_output_limit')
        payload = {'model': self.model, 'messages': messages,
                   'max_completion_tokens': max_output, 'temperature': 0, 'stream': False, **self.extras}
        if tools:
            if any(t.get('type') != 'function' for t in tools):
                raise ProviderError('provider_tool_type')
            choice = 'auto'
            if must_call:
                choice = 'required' if must_call == 'required' else {'type': 'function', 'function': {'name': must_call}}
            payload.update(tools=tools, tool_choice=choice, parallel_tool_calls=False)
        return json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8')

    def refusal(self, error):
        code = {400: 'provider_bad_request', 401: 'provider_auth', 403: 'provider_denied',
                404: 'provider_model_unavailable', 429: 'provider_rate_limited'}.get(error.code, 'provider_http')
        return ProviderError(code, http_status=error.code,
                             retry_after=retry_after(error.headers) if error.code == 429 else None)

    def complete(self, messages, tools, *, max_output=600, must_call=None):
        body = self.payload(messages, tools, max_output, must_call)
        if len(body) > self.max_body:
            raise ProviderError('provider_context_limit')
        request = Request(self.endpoint, data=body, headers={
            'Authorization': 'Bearer ' + self._key, 'Content-Type': 'application/json',
            'User-Agent': 'AI-Courses-A1/1.0',
        }, method='POST')
        try:
            with request_deadline(self.timeout):
                with self._transport(request, timeout=self.timeout) as response:
                    raw = response.read(self.response_limit + 1)
                    self.window.update(getattr(response, 'headers', None))
            if len(raw) > self.response_limit:
                raise ProviderError('provider_response_limit')
            result = parse_completion(strict_json(raw), max_arguments=self.max_arguments, forced=bool(must_call))
            if result.output_tokens > max_output:
                raise ProviderError('provider_usage_inconsistent')
            return result
        except HTTPError as error:
            refusal = self.refusal(error)
            error.close()
            raise refusal from None
        except (TimeoutError, socket.timeout):
            raise ProviderError('provider_timeout') from None
        except (OSError, IncompleteRead) as error:
            cause = error.reason if isinstance(error, URLError) else error
            transient = (isinstance(cause, (ConnectionError, IncompleteRead, TimeoutError, ssl.SSLEOFError))
                         or getattr(cause, 'errno', None) in
                         (socket.EAI_AGAIN, errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ENETRESET))
            raise ProviderError('provider_network', retry_after=2 if transient else None) from None
        except (ValueError, UnicodeError, RecursionError):
            raise ProviderError('provider_protocol') from None
