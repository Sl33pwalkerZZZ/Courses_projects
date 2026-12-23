import signal
import time
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import OperationalError
from agent_core.feasibility import ProofError
from agent_core.state import recover
from agent_core.worker import worker_lock, process_one


class Command(BaseCommand):
    help='Run the single-process A1 pilot worker. No automatic external retries.'

    def add_arguments(self, parser):
        parser.add_argument('--once',action='store_true')

    def handle(self,*args,**options):
        if not getattr(settings,'AGENT_RUNTIME_ENABLED',False):
            raise CommandError('agent_runtime_disabled')
        old=signal.getsignal(signal.SIGTERM)
        def stop(signum,frame):
            raise KeyboardInterrupt()
        signal.signal(signal.SIGTERM,stop)
        try:
            with worker_lock():
                recover()
                while True:
                    worked=process_one()
                    if options['once']:
                        return
                    if not worked:
                        time.sleep(1)
        except KeyboardInterrupt:
            self.stdout.write('worker_stopped')
        except ProofError as error:
            raise CommandError(str(error)) from None
        except OperationalError:
            raise CommandError('worker_database_unavailable') from None
        finally:
            signal.signal(signal.SIGTERM,old)
