"""OpenAI adapter for the heavier course-generator tasks. Chats stay on Groq.

The Chat Completions contract is the same, so transport, bounds and strict parsing are inherited.
"""
import json

from .base import ProviderError
from .groq import GroqProvider

MODEL = 'gpt-5.4'
MODELS = (MODEL, 'gpt-4.1-mini')  # OpenAI shuts gpt-4.1-mini down on 2027-01-14.


class OpenAIProvider(GroqProvider):
    endpoint = 'https://api.openai.com/v1/chat/completions'
    mvp_models = MODELS
    context_limit = 90000
    output_limit, body_limit, response_limit, timeout_limit = 8000, 160000, 400000, 180

    def __init__(self, *, api_key, policy, model=MODEL, timeout=180, transport=None):
        super().__init__(api_key=api_key, model=model, timeout=timeout, transport=transport, policy=policy)
        self.extras = {'store': False}
        if model.startswith('gpt-5'):
            # Chat Completions accepts function tools and temperature for GPT-5.4 only without reasoning.
            self.extras['reasoning_effort'] = 'none'

    def refusal(self, error):
        """An empty balance is also reported as HTTP 429, but waiting cannot help."""
        if error.code == 429:
            try:
                if json.loads(error.read(4000))['error']['code'] == 'insufficient_quota':
                    return ProviderError('provider_quota', http_status=429)
            except (OSError, ValueError, KeyError, TypeError):
                pass
        return super().refusal(error)
