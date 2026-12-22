"""Reproducible local MOCK demo. See README. No working database or live calls."""
import argparse
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]


def configure(root):
    root = Path(root).resolve()
    if not root.is_dir() or root.is_relative_to(REPO) or root == Path('/'):
        raise RuntimeError('Use a new existing private directory outside the repository')
    if root.stat().st_mode & 0o077:
        raise RuntimeError('Demo directory must have mode 700')
    marker = root / 'demo-config.json'
    if not marker.exists():
        if any(root.iterdir()):
            raise RuntimeError('New demo root must be empty')
        data = {'secret': secrets.token_urlsafe(64), 'password': secrets.token_urlsafe(18)}
        fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream)
    if marker.is_symlink() or marker.stat().st_mode & 0o077:
        raise RuntimeError('Private demo config required')
    data = json.loads(marker.read_text())
    os.environ.update(AGENT_ISOLATED_ROOT=str(root),
        DJANGO_SETTINGS_MODULE='scripts.agent_demo.settings', DJANGO_ENV='development',
        DJANGO_SECRET_KEY=data['secret'], GROQ_API_KEY='', AI_COURSES_ENABLE_CERTIFICATES='0')
    sys.path.insert(0, str(REPO))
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
    if settings.AGENT_LIVE_ENABLED or settings.CERTIFICATES_ENABLED:
        raise RuntimeError('Demo must disable live inference and certificates')
    for p in (settings.MEDIA_ROOT, settings.PUBLIC_MEDIA_ROOT):
        Path(p).mkdir(exist_ok=True)
    return root, data


def smoke():
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIClient
    from agent_core.worker import process_one, worker_lock
    from agent_core.models import AgentRun
    from scripts.agent_demo.runtime import MockBudget, MockProvider
    import uuid
    client = APIClient()
    client.force_authenticate(get_user_model().objects.get(username='demo_student'))
    with worker_lock():
        for profile in ('architect', 'tutor'):
            response = client.post('/api/agents/runs/', {'profile': profile,
                'goal': 'MOCK: помоги разобраться в моём уроке',
                'idempotency_key': str(uuid.uuid4())}, format='json')
            assert response.status_code == 201, response.status_code
            assert process_one(provider=MockProvider(), budget=MockBudget())
            row = AgentRun.objects.get(pk=response.data['id'])
            assert row.status == 'succeeded' and row.result.startswith('MOCK')
            assert row.events.count() >= 9
            print(profile, row.status, 'persistent events:', row.events.count())
    client.force_authenticate(get_user_model().objects.get(username='demo_instructor'))
    assert client.get('/api/agents/runs/').data == []
    assert client.get(f'/api/agents/runs/{row.pk}/').status_code == 404
    print('MOCK smoke PASS; owner isolation PASS; no live inference')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['init', 'check', 'start', '_web', '_worker'])
    parser.add_argument('--root', required=True)
    parser.add_argument('--api-port', type=int, default=8291)
    parser.add_argument('--web-port', type=int, default=5291)
    args = parser.parse_args()
    root, data = configure(args.root)
    from django.conf import settings
    from django.core.management import call_command
    if args.mode in ('init', 'check', 'start'):
        print('Verified isolated database:', settings.DATABASES['default']['NAME'])
        if not Path(settings.DATABASES['default']['NAME']).exists():
            call_command('migrate', interactive=False, verbosity=0)
            from scripts.agent_demo.runtime import seed
            seed(data['password'])
        call_command('check')
    if args.mode == 'check':
        smoke()
    elif args.mode == 'init':
        print('Synthetic users: demo_student / demo_instructor; private password in', root / 'demo-config.json')
    elif args.mode == '_web':
        call_command('runserver', f'127.0.0.1:{args.api_port}', use_reloader=False)
    elif args.mode == '_worker':
        from agent_core.worker import process_one, worker_lock
        from scripts.agent_demo.runtime import MockBudget, MockProvider
        with worker_lock():
            while True:
                if not process_one(provider=MockProvider(), budget=MockBudget()):
                    time.sleep(1)
    elif args.mode == 'start':
        for port in (args.api_port, args.web_port):
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', port))
        env = {**os.environ, 'AGENT_DEMO_API_PORT': str(args.api_port)}
        commands = [[sys.executable, '-B', str(Path(__file__).resolve()), mode,
                     '--root', str(root), '--api-port', str(args.api_port)]
                    for mode in ('_web', '_worker')]
        commands.append(['node', str(REPO / 'frontend/node_modules/vite/bin/vite.js'),
            '--config', str(REPO / 'scripts/agent_demo/vite.config.mjs'), '--port', str(args.web_port)])
        children = []
        def stop(*unused):
            raise KeyboardInterrupt
        signal.signal(signal.SIGTERM, stop)
        try:
            for index, command in enumerate(commands):
                with (root / f'service-{index}.log').open('ab') as log:
                    children.append(subprocess.Popen(command, cwd=REPO, env=env, stdout=log, stderr=log))
            print(f'MOCK preview: http://127.0.0.1:{args.web_port}/agents', flush=True)
            print('Synthetic credentials stored privately in', root / 'demo-config.json', flush=True)
            while all(p.poll() is None for p in children):
                time.sleep(1)
            raise RuntimeError('Demo service stopped; inspect private service logs')
        except KeyboardInterrupt:
            pass
        finally:
            for process in children:
                if process.poll() is None:
                    process.terminate()
            for process in children:
                process.wait(timeout=15)


if __name__ == '__main__':
    main()
