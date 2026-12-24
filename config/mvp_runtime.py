"""Opt-in Course Generator MVP overlay. Requires AGENT_ISOLATED_ROOT outside the repository.

Live inference, web search and lesson-text export each stay off until configured explicitly.
"""
from .agent_runtime import *  # noqa: F403

INSTALLED_APPS = [*INSTALLED_APPS, 'learning']  # noqa: F405
ROOT_URLCONF = 'learning.urls'
AGENT_RUNTIME_ENABLED = True
AGENT_PROVIDER_MODE = 'off'                  # 'mock' | 'live' | 'off'; shown honestly in the interface.
AGENT_MVP_BUDGET = None                      # See agent_core/spend.py.
AGENT_MVP_MODEL = 'openai/gpt-oss-120b'      # Tutor chat, Groq.
AGENT_GENERATION_MODEL = 'gpt-4.1-mini'      # Curricula and lessons, OpenAI. Shut down by OpenAI on 2027-01-14.
LEARNING_WEB_SEARCH_ENABLED = False
LEARNING_SEARCH_PROVIDER = os.environ.get('LEARNING_SEARCH_PROVIDER', 'docs')  # noqa: F405  'docs' (own index) | 'tavily'
LEARNING_SEARCH_INDEX = MEDIA_ROOT.parent/'search-index.sqlite3'  # noqa: F405
LEARNING_LESSON_EXTERNAL_PROCESSING = False
LEARNING_RUNS_PER_HOUR = 40
