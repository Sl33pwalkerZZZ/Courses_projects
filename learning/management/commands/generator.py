"""Connect the AI course generator to this site and control its spending. See README."""
from contextlib import closing
from datetime import datetime
from pathlib import Path
import sqlite3

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from agent_core.feasibility import ProofError
from agent_core.providers.pricing import PRICES
from agent_core.spend import save_grant, switch_grant, usage


class Command(BaseCommand):
    help = 'setup: copy the database, add tables, load sources. authorize | off | on | status | index.'

    def add_arguments(self, parser):
        parser.add_argument('action', choices=['setup', 'authorize', 'off', 'on', 'status', 'index'])
        parser.add_argument('--name', help='who approved the allowance and when')
        parser.add_argument('--usd', type=float)
        parser.add_argument('--requests', type=int)
        parser.add_argument('--usd-per-day', type=float, default=2, help='limit for one person in 24 hours')
        parser.add_argument('--model', choices=list(PRICES))
        parser.add_argument('--no-web-search', action='store_true')

    def handle(self, *args, **options):
        root = Path(settings.GENERATOR_ROOT)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.grant = root / 'authorization.json'
        getattr(self, options['action'])(options)

    def setup(self, options):
        copy = backup(settings.DATABASES['default']['NAME'], settings.BASE_DIR / '.local-course-backups')
        self.stdout.write(f'Database copy, checked: {copy}')
        call_command('migrate', interactive=False, verbosity=1, stdout=self.stdout)
        call_command('load_learning_sources', stdout=self.stdout)
        self.stdout.write('The generator is connected. It stays off until: manage.py generator authorize')

    def authorize(self, options):
        if not options['name'] or not options['usd'] or not options['requests']:
            raise CommandError('authorize requires --name, --usd and --requests')
        try:
            save_grant(self.grant, options['name'], options['usd'], options['requests'], usd_per_day=options['usd_per_day'],
                       model=options['model'], web_search=not options['no_web_search'])
        except ProofError:
            raise CommandError('Not saved: --usd up to 5, --requests up to 1000, --name 3-80 characters') from None
        self.stdout.write('Allowance saved. Restart the site to apply it.')

    def off(self, options, enabled=False):
        if not switch_grant(self.grant, enabled):
            raise CommandError('There is no allowance yet')
        self.stdout.write(f"The generator is {'on' if enabled else 'off'} after the site restarts.")

    def on(self, options):
        self.off(options, enabled=True)

    def status(self, options):
        try:
            used = usage()
        except ProofError:
            self.stdout.write('The generator is off')
            return
        self.stdout.write(f"Allowance '{used['authorization']}': {used['requests']}/{used['request_limit']} requests, "
                          f"${used['cost'] / 1e9:.4f} settled, ${used['uncertain'] / 1e9:.4f} uncertain, "
                          f"limit ${used['cost_limit'] / 1e9:.2f}; ${settings.AGENT_USER_USD_PER_DAY} per person a day")

    def index(self, options):
        from learning.search import refresh_all
        if refresh_all(report=self.stdout.write):
            raise CommandError('Some sites were not refreshed; their previous catalogs are kept')


def backup(source, folder):
    """A consistent copy even while the site is running, verified before anything changes."""
    folder.mkdir(mode=0o700, exist_ok=True)
    target = folder / f'db-before-generator-{datetime.now():%Y%m%d-%H%M%S}.sqlite3'
    if target.exists() or not Path(source).is_file():
        raise CommandError('Database copy failed: check the database path')
    with closing(sqlite3.connect(source)) as live, closing(sqlite3.connect(target)) as copy:
        live.backup(copy)
        if copy.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise CommandError('Database copy is damaged; nothing was changed')
    return target
