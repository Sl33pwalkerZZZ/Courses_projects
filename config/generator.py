"""AI course generator on the main site: staff only and off until the owner grants a budget.

The grant is a private file written by `manage.py generator authorize`; without it every generator
address answers 404 and nothing is ever sent to a model. The folder is not in Git and holds no keys.
"""
import json
import os
from pathlib import Path
import sys


def generator_settings(base_dir, environ=None, argv=None):
    environ, argv = os.environ if environ is None else environ, sys.argv if argv is None else argv
    root = Path(environ.get('GENERATOR_ROOT') or Path(base_dir) / '.local-generator')
    grant = {}
    if argv[1:2] != ['test']:  # Tests must never see a real allowance.
        try:
            grant = json.loads((root / 'authorization.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            pass
    if not isinstance(grant, dict) or grant.get('enabled') is not True:
        grant = {}
    live = bool(grant)
    return {
        'GENERATOR_ROOT': root,
        'AGENT_RUNTIME_ENABLED': live,
        'AGENT_LIVE_ENABLED': live,
        'AGENT_PROVIDER_MODE': 'live' if live else 'off',      # 'mock' | 'live' | 'off'; shown honestly in the interface.
        'AGENT_STAFF_ONLY': True,                              # Students get 404, as if the generator did not exist.
        'AGENT_MVP_BUDGET': grant.get('budget'),               # See agent_core/spend.py.
        'AGENT_USER_USD_PER_DAY': grant.get('usd_per_day', 2),
        'AGENT_MVP_MODEL': 'openai/gpt-oss-120b',              # Tutor chat, Groq.
        'AGENT_GENERATION_MODEL': grant.get('model') or 'gpt-5.4',  # Curricula and lessons, OpenAI.
        'AGENT_BUDGET_PATH': None,                             # The A1 pilot chat has no allowance here.
        'AGENT_WORKER_LOCK': root / 'worker.lock',
        'LEARNING_WEB_SEARCH_ENABLED': live and grant.get('web_search') is True,
        'LEARNING_SEARCH_PROVIDER': environ.get('LEARNING_SEARCH_PROVIDER', 'docs'),  # 'docs' (own index) | 'tavily'
        'LEARNING_SEARCH_INDEX': root / 'search-index.sqlite3',
        'LEARNING_LESSON_EXTERNAL_PROCESSING': False,          # Platform lessons are never sent to a model.
        'LEARNING_RUNS_PER_HOUR': 40,
    }
