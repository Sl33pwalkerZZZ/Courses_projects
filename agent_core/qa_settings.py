"""Reproducible opt-in QA only; AGENT_ISOLATED_ROOT is mandatory and external."""
from config.agent_runtime import *  # noqa: F403
from pathlib import Path
import os

QA_ROOT = Path(os.environ['AGENT_ISOLATED_ROOT']).resolve()
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3', 'NAME':QA_ROOT/'agent.sqlite3',
                        'TEST':{'NAME':QA_ROOT/'test.sqlite3'}}}
AGENT_RUNTIME_ENABLED = True
AGENT_LIVE_ENABLED = False
ALLOWED_HOSTS = ['localhost','127.0.0.1','testserver']
MAILERS = {'default': {'BACKEND':'django.core.mail.backends.locmem.EmailBackend'}}
CACHES = {'default': {'BACKEND':'django.core.cache.backends.locmem.LocMemCache'}}
CERTIFICATES_ENABLED = False
