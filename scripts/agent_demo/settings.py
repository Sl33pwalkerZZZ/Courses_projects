"""Synthetic MOCK environment only. Never enable live providers here."""
import os

from learning.qa_settings import *  # noqa: F403

SECRET_KEY_FALLBACKS = []
SIMPLE_JWT = {**globals().get('SIMPLE_JWT', {}), 'SIGNING_KEY': SECRET_KEY}  # noqa: F405
SESSION_COOKIE_NAME = 'agent_mock_session'
CSRF_COOKIE_NAME = 'agent_mock_csrf'

LEARNING_COURSE_TEST_NO_QUOTAS = os.environ.get('MVP_COURSE_TEST_NO_QUOTAS') == '1'
