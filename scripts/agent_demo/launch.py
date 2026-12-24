"""Reproducible local MVP: isolated MOCK by default, LIVE only after `authorize`. See README.

The working database, media and settings are never opened. Works on Linux, macOS and Windows.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]
POSIX = os.name == 'posix'  # Windows has no mode bits; the directory inherits the user profile ACL.
DEFAULT_ROOT = Path.home() / '.ai-courses-mvp'


def private(path):
    return not POSIX or not path.stat().st_mode & 0o077


def configure(root, *, live=False):
    root = Path(root).resolve()
    if not root.is_dir() or root.is_relative_to(REPO) or root == Path(root.anchor):
        raise RuntimeError('Use a new existing private directory outside the repository')
    if not private(root):
        raise RuntimeError('Demo directory must have mode 700')
    marker = root / 'demo-config.json'
    if not marker.exists():
        if any(root.iterdir()):
            raise RuntimeError('New demo root must be empty')
        data = {'secret': secrets.token_urlsafe(64), 'password': secrets.token_urlsafe(18)}
        fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream)
    if marker.is_symlink() or not private(marker):
        raise RuntimeError('Private demo config required')
    data = json.loads(marker.read_text())
    os.environ.update(AGENT_ISOLATED_ROOT=str(root), DJANGO_ENV='development', DJANGO_SECRET_KEY=data['secret'],
        DJANGO_SETTINGS_MODULE=f"scripts.agent_demo.{'live_settings' if live else 'settings'}",
        AI_COURSES_ENABLE_CERTIFICATES='0', PYTHONUTF8='1')
    if not live:
        os.environ.update(GROQ_API_KEY='', OPENAI_API_KEY='', TAVILY_API_KEY='')
    sys.path.insert(0, str(REPO))
    if not live:
        from scripts.agent_demo.runtime import isolate_network
        isolate_network()
    import django
    django.setup()
    from django.conf import settings
    paths = [settings.DATABASES['default']['NAME'], settings.DATABASES['default']['TEST']['NAME'],
             settings.MEDIA_ROOT, settings.PUBLIC_MEDIA_ROOT, settings.AGENT_WORKER_LOCK,
             settings.AGENT_BUDGET_PATH]
    if not all(Path(p).resolve().is_relative_to(root) for p in paths):
        raise RuntimeError('Isolation path mismatch')
    if settings.CERTIFICATES_ENABLED or (settings.AGENT_LIVE_ENABLED and not live):
        raise RuntimeError('Demo must disable live inference and certificates')
    for p in (settings.MEDIA_ROOT, settings.PUBLIC_MEDIA_ROOT):
        Path(p).mkdir(exist_ok=True)
    return root, data


def prepare(data):
    """Idempotent: migrate and seed only the verified isolated database."""
    from django.conf import settings
    from django.core.management import call_command
    from scripts.agent_demo.runtime import seed, seed_sources
    print('Isolated database:', settings.DATABASES['default']['NAME'])
    fresh = not Path(settings.DATABASES['default']['NAME']).exists()
    call_command('migrate', interactive=False, verbosity=0)
    if fresh:
        seed(data['password'])
    print('Learning sources:', seed_sources())
    call_command('check')


def smoke():
    """Real API, database, tools and worker with the deterministic provider."""
    import uuid
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIClient
    from agent_core.models import AgentRun
    from agent_core.spend import LocalBudget
    from agent_core.worker import process_one, worker_lock
    from scripts.agent_demo.runtime import MockProvider

    def ok(response, *codes):
        assert response.status_code in (codes or (200, 201, 202)), (response.status_code, response.data)
        return response.data

    def work():
        assert process_one(provider=MockProvider(), budget=LocalBudget)

    MockProvider.delay = 0
    User, key = get_user_model(), lambda: str(uuid.uuid4())
    student, author = APIClient(), APIClient()
    student.force_authenticate(User.objects.get(username='demo_student'))
    author.force_authenticate(User.objects.get(username='demo_instructor'))
    with worker_lock():
        for profile in ('architect', 'tutor'):
            run = ok(student.post('/api/agents/runs/', {'profile': profile, 'idempotency_key': key(),
                                                       'goal': 'MOCK: помоги разобраться в моём уроке'}, format='json'))
            work()
            assert AgentRun.objects.get(pk=run['id']).result.startswith('MOCK')
        base = '/api/learning/paths/'
        plan = ok(student.post(base, {'goal': 'Хочу изучить Python с нуля', 'minutes': 30, 'level': 'beginner',
                                      'language': 'ru', 'idempotency_key': key()}, format='json'))
        work()
        url = f"{base}{plan['id']}/"
        proposal = ok(student.get(url))['proposal']
        exact = {k: proposal[k] for k in ('number', 'content_hash')}
        ok(student.post(url + 'confirm/', exact, format='json'))
        work()
        unit = ok(student.get(f'{url}units/u01/'))
        assert unit['status'] == 'ready' and any(b['type'] == 'quiz' for b in unit['content']['blocks'])
        assert author.get(url).status_code == 404 and student.get('/api/studio/ai-courses/').status_code == 403
        print('Personal path: proposal, confirmation and first lesson:', len(proposal['content']['units']), 'units')
        base = '/api/studio/ai-courses/'
        draft = ok(author.post(base, {'goal': 'Основы Python для начинающих', 'minutes': 45, 'level': 'beginner', 'language': 'ru',
                                      'audience': 'Студенты первого курса', 'lessons': 3, 'idempotency_key': key()}, format='json'))
        work()
        url = f"{base}{draft['id']}/"
        proposal = ok(author.get(url))['proposal']
        ok(author.post(url + 'confirm/', {k: proposal[k] for k in exact}, format='json'))
        work()
        ok(author.post(url + 'prepare-all/', format='json'))
        while process_one(provider=MockProvider(), budget=LocalBudget):
            pass
        review = ok(author.get(url + 'import/'))
        assert review['ready'], review
        from courses.models import Direction
        course = ok(author.post(url + 'import/', {'content_hash': review['content_hash'], 'confirm': True,
                    'direction': Direction.objects.first().pk, 'enrollment_mode': 'approval'}, format='json'))
        assert course['is_published'] is False
        print('Course draft imported as an unpublished course:', course['slug'])
    print('MOCK smoke PASS; owner isolation PASS; no live inference')


def authorize(root, args):
    """Record the owner's explicit spending limit. No credential is written."""
    if not args.name or not args.usd or not args.requests:
        raise SystemExit('authorize requires --name, --usd and --requests')
    grant = {'budget': {'authorization': args.name, 'usd': args.usd, 'requests': args.requests}, 'web_search': args.web_search}
    if args.model:
        grant['model'] = args.model
    from agent_core.providers.pricing import PRICES
    from agent_core.spend import authorization
    from django.conf import settings
    settings.AGENT_MVP_BUDGET = grant['budget']
    authorization()  # Validates the ceiling before anything is saved.
    if args.model and args.model not in PRICES:
        raise SystemExit(f"Unknown model; use one of: {', '.join(PRICES)}")
    (root / 'live-authorization.json').write_text(json.dumps(grant, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f"Live allowance '{args.name}': up to ${args.usd} and {args.requests} requests; web search: {args.web_search}")


def spend_report(root):
    from django.conf import settings
    from agent_core.feasibility import ProofError
    from agent_core.spend import usage
    grant = root / 'live-authorization.json'
    if grant.is_file():
        settings.AGENT_MVP_BUDGET = json.loads(grant.read_text(encoding='utf-8'))['budget']
    try:
        used = usage()
    except ProofError:
        print('Live inference: not authorized')
        return
    print(f"Live allowance '{used['authorization']}': {used['requests']}/{used['request_limit']} requests, "
          f"${used['cost'] / 1e9:.4f} settled, ${used['uncertain'] / 1e9:.4f} uncertain, limit ${used['cost_limit'] / 1e9:.2f}")


def worker(live, root):
    from agent_core.spend import LocalBudget
    from agent_core.state import recover
    from agent_core.worker import process_one, worker_lock
    from scripts.agent_demo.runtime import MockProvider
    options = {} if live else {'provider': MockProvider(), 'budget': LocalBudget}
    with worker_lock():
        recover()
        while not (root / 'stop').exists():
            if not process_one(**options):
                time.sleep(0.5)


def busy(port):
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(('127.0.0.1', port)) == 0


def start(root, args):
    live = args.live
    node = shutil.which('node')
    vite = REPO / 'frontend/node_modules/vite/bin/vite.js'
    if not node or not vite.is_file():
        raise SystemExit('Install Node.js and frontend dependencies first: cd frontend && npm ci')
    for port in (args.api_port, args.web_port):
        if busy(port):
            raise SystemExit(f'Port {port} is already in use; stop the other copy or pass --api-port/--web-port')
    (root / 'stop').unlink(missing_ok=True)
    env = {**os.environ, 'AGENT_DEMO_API_PORT': str(args.api_port), 'AGENT_DEMO_MODE': 'live' if live else 'mock'}
    commands = [[sys.executable, '-B', str(Path(__file__).resolve()), mode, '--root', str(root),
                 '--api-port', str(args.api_port), *(['--live'] if live else [])] for mode in ('_web', '_worker')]
    commands.append([node, str(vite), '--config', str(REPO / 'scripts/agent_demo/vite.config.mjs'), '--port', str(args.web_port)])
    children = []

    def interrupt(*unused):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupt)
    try:
        for name, command in zip(('api', 'worker', 'web'), commands):
            with (root / f'service-{name}.log').open('ab') as log:
                children.append(subprocess.Popen(command, cwd=REPO, env=env, stdout=log, stderr=log))
        deadline = time.monotonic() + 60
        while not (busy(args.api_port) and busy(args.web_port)):
            if time.monotonic() > deadline or any(p.poll() is not None for p in children):
                raise RuntimeError(f'Service did not start; inspect {root}/service-*.log')
            time.sleep(0.3)
        print(f"{'LIVE' if live else 'MOCK'} MVP: http://127.0.0.1:{args.web_port}/", flush=True)
        print('Users demo_student and demo_instructor; password in', root / 'demo-config.json', flush=True)
        print('Stop: Ctrl+C here or the same command with "stop"', flush=True)
        while not (root / 'stop').exists():
            if any(p.poll() is not None for p in children):
                if (root / 'stop').exists():
                    break
                raise RuntimeError(f'A service stopped; inspect {root}/service-*.log')
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for process in children:
            if process.poll() is None:
                process.terminate()
        for process in children:
            process.wait(timeout=15)
        (root / 'stop').unlink(missing_ok=True)
        print('Stopped', flush=True)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['init', 'check', 'start', 'status', 'stop', 'authorize', 'index', '_web', '_worker'])
    parser.add_argument('--root', default=str(DEFAULT_ROOT), help='private directory outside the repository')
    parser.add_argument('--live', action='store_true', help='use authorized live inference instead of MOCK')
    parser.add_argument('--api-port', type=int, default=8291)
    parser.add_argument('--web-port', type=int, default=5291)
    parser.add_argument('--name', help='authorize: who approved the allowance and when')
    parser.add_argument('--usd', type=float)
    parser.add_argument('--requests', type=int)
    parser.add_argument('--model', help='course generation model; the default is AGENT_GENERATION_MODEL')
    parser.add_argument('--web-search', action='store_true')
    args = parser.parse_args()
    if args.mode == 'stop':
        # The launcher ends its own children; no process is ever killed by name or guessed id.
        root = Path(args.root)
        if not (root / 'demo-config.json').is_file():
            raise SystemExit('No MVP environment in this root')
        if busy(args.web_port) or busy(args.api_port):
            (root / 'stop').touch()
            print('Stop requested')
        else:
            print('Not running')
        return
    if Path(args.root) == DEFAULT_ROOT and args.mode in ('init', 'check', 'start', 'authorize'):
        DEFAULT_ROOT.mkdir(mode=0o700, exist_ok=True)
    if args.mode == 'check' and args.live:
        raise SystemExit('check is MOCK only: it must never spend the allowance')
    root, data = configure(args.root, live=args.live or args.mode == 'index')  # The index needs the network, not a model.
    if args.mode in ('init', 'check', 'start', 'authorize'):
        prepare(data)
    if args.mode == 'check':
        smoke()
    elif args.mode == 'init':
        print('Synthetic users: demo_student / demo_instructor; private password in', root / 'demo-config.json')
    elif args.mode == 'authorize':
        authorize(root, args)
    elif args.mode == 'index':
        from learning.search import refresh_all
        if refresh_all():
            raise SystemExit('Some sites were not refreshed; their previous catalogs are kept')
    elif args.mode == 'status':
        for name, port in (('API', args.api_port), ('Interface', args.web_port)):
            print(f"{name}: {'running' if busy(port) else 'stopped'} (port {port})")
        spend_report(root)
    elif args.mode == '_web':
        from django.core.management import call_command
        call_command('runserver', f'127.0.0.1:{args.api_port}', use_reloader=False)
    elif args.mode == '_worker':
        worker(args.live, root)
    elif args.mode == 'start':
        from django.conf import settings
        if args.live and not settings.AGENT_LIVE_ENABLED:
            raise SystemExit('LIVE is not authorized. Run: launch.py authorize --name "..." --usd 1 --requests 60')
        if args.live:
            from courses.ai_guide import environment_value
            from agent_core.providers.openai import MODELS
            if not environment_value('GROQ_API_KEY'):
                raise SystemExit('LIVE needs GROQ_API_KEY in the environment or in the local .env file')
            if settings.AGENT_GENERATION_MODEL in MODELS and not environment_value('OPENAI_API_KEY'):
                raise SystemExit('Course generation needs OPENAI_API_KEY in the environment or in the local .env file')
            if settings.LEARNING_WEB_SEARCH_ENABLED and settings.LEARNING_SEARCH_PROVIDER == 'tavily':
                if not environment_value('TAVILY_API_KEY'):
                    raise SystemExit('Tavily search needs TAVILY_API_KEY in the environment or in the local .env file')
            elif settings.LEARNING_WEB_SEARCH_ENABLED:
                from learning.search import outdated, refresh_all
                refresh_all(outdated())  # A site that does not answer keeps its previous catalog.
            if not environment_value('YOUTUBE_API_KEY'):
                print('Videos in lessons are off: add YOUTUBE_API_KEY to the local .env file (see README)')
        start(root, args)


if __name__ == '__main__':
    main()
