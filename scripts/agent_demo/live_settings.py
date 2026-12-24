"""Isolated database with explicitly authorized live inference.

The allowance comes from <root>/live-authorization.json, written only by `launch.py authorize`.
Credentials stay in the environment or the ignored .env file and are never stored in the root.
"""
import json
from .settings import *  # noqa: F403

_file = QA_ROOT / 'live-authorization.json'  # noqa: F405
_grant = json.loads(_file.read_text(encoding='utf-8')) if _file.is_file() else {}
AGENT_MVP_BUDGET = _grant.get('budget')
AGENT_GENERATION_MODEL = _grant.get('model', AGENT_GENERATION_MODEL)  # noqa: F405
AGENT_LIVE_ENABLED = AGENT_MVP_BUDGET is not None
AGENT_PROVIDER_MODE = 'live' if AGENT_LIVE_ENABLED else 'off'
LEARNING_WEB_SEARCH_ENABLED = AGENT_LIVE_ENABLED and _grant.get('web_search') is True
SESSION_COOKIE_NAME = 'agent_live_session'
CSRF_COOKIE_NAME = 'agent_live_csrf'
