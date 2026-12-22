"""Synthetic MOCK environment only. Never enable live providers here."""
from agent_core.qa_settings import *  # noqa: F403

AGENT_BUDGET_PATH = QA_ROOT / 'mock-only-budget.json'  # noqa: F405
SECRET_KEY_FALLBACKS = []
SIMPLE_JWT = {**globals().get('SIMPLE_JWT', {}), 'SIGNING_KEY': SECRET_KEY}  # noqa: F405
SESSION_COOKIE_NAME = 'agent_mock_session'
CSRF_COOKIE_NAME = 'agent_mock_csrf'
