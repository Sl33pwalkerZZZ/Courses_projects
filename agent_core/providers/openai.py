"""OpenAI adapter for the heavier course-generator tasks. Chats stay on Groq.

The Chat Completions contract is the same, so transport, bounds and strict parsing are inherited.
"""
import json

from .base import ProviderError
from .groq import GroqProvider

MODEL = 'gpt-4.1-mini'  # OpenAI shuts it down on 2027-01-14; see AGENT_GENERATION_MODEL.
MODELS = (MODEL,)


class OpenAIProvider(GroqProvider):
    endpoint = 'https://api.openai.com/v1/chat/completions'
    mvp_models = MODELS
    extras = {'store': False}  # No reasoning options: this model rejects them.

    def __init__(self, *, api_key, policy, model=MODEL, timeout=60, transport=None):
        super().__init__(api_key=api_key, model=model, timeout=timeout, transport=transport, policy=policy)

    def refusal(self, error):
        """An empty balance is also reported as HTTP 429, but waiting cannot help."""
        if error.code == 429:
            try:
                if json.loads(error.read(4000))['error']['code'] == 'insufficient_quota':
                    return ProviderError('provider_quota', http_status=429)
            except (OSError, ValueError, KeyError, TypeError):
                pass
        return super().refusal(error)
