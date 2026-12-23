from django.core.management.base import BaseCommand
from learning.sources import load_packs


class Command(BaseCommand):
    help = 'Install the curated learning source packs from the repository (idempotent, no network).'

    def handle(self, *args, **options):
        self.stdout.write(f'sources: {load_packs()}')
