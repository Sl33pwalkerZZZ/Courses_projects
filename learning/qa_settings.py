"""Isolated MOCK/test settings. AGENT_ISOLATED_ROOT is mandatory and external."""
from config.mvp_runtime import *  # noqa: F403
from agent_core.qa_settings import (  # noqa: F401
    ALLOWED_HOSTS, CACHES, CERTIFICATES_ENABLED, DATABASES, MAILERS, QA_ROOT)

AGENT_LIVE_ENABLED = False
AGENT_PROVIDER_MODE = 'mock'
AGENT_BUDGET_PATH = QA_ROOT / 'mock-only-budget.json'
