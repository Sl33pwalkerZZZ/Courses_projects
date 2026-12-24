"""Opt-in A1 pilot settings; local settings and production remain unchanged.

QA must override database/media paths before setup/migrate. No live enable by default.
"""
from .settings import *  # noqa: F403
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured

_root = os.environ.get('AGENT_ISOLATED_ROOT', '')
if not _root or not Path(_root).is_absolute():
    raise ImproperlyConfigured('AGENT_ISOLATED_ROOT must name an existing isolated directory.')
_root = Path(_root).resolve()
if not _root.is_dir() or _root.is_relative_to(Path(BASE_DIR).resolve()):  # noqa: F405
    raise ImproperlyConfigured('Agent pilot root must exist outside the working repository.')
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':_root/'agent.sqlite3'}}
MEDIA_ROOT = _root/'private'
PUBLIC_MEDIA_ROOT = _root/'public'
AGENT_WORKER_LOCK = _root/'worker.lock'
AGENT_BUDGET_PATH = Path(BASE_DIR)/'docs/architecture/A1_LIVE_USAGE.json'  # noqa: F405

# Never inherit the allowance or the access rule of the main site.
AGENT_RUNTIME_ENABLED = False
AGENT_LIVE_ENABLED = False
AGENT_PROVIDER_MODE = 'off'
AGENT_MVP_BUDGET = None
AGENT_STAFF_ONLY = False
AGENT_USER_USD_PER_DAY = None
LEARNING_WEB_SEARCH_ENABLED = False
