"""Single SQLite pilot worker; no retry of interrupted inference."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
from django.conf import settings
from .feasibility import ProofError
from .live_budget import LiveBudget
from .models import AgentRun
from .providers.base import ProviderError
from .providers.groq import GroqProvider, MODEL
from .providers.pricing import verify_pricing
from .runner import run_agent
from .state import claim, emit, finish

SAFE_ERRORS = {'run_cancelled','lease_lost','tool_denied','tool_arguments','tool_limit',
    'tool_result_limit','iteration_limit','answer_invalid','context_limit','agent_access_denied',
    'provider_timeout','provider_network','provider_auth','provider_denied','provider_protocol',
    'provider_rate_limited','provider_http','provider_model_unavailable','provider_response_limit',
    'budget_busy','budget_usage_uncertain','budget_cost','budget_output','budget_requests',
    'budget_tools','budget_pricing_unverified','budget_pricing_changed','worker_interrupted',
    'agent_live_disabled'}


@contextmanager
def worker_lock():
    path = Path(settings.AGENT_WORKER_LOCK)
    if not path.is_absolute():
        raise ProofError('worker_lock_configuration')
    fd = os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    locked=False
    try:
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locked=True
        except BlockingIOError:
            raise ProofError('worker_busy') from None
        yield
    finally:
        if locked:
            fcntl.flock(fd,fcntl.LOCK_UN)
        os.close(fd)


def process_one(*, provider=None, budget=None):
    """Caller MUST hold worker_lock for the process lifetime. Inject mocks only in QA."""
    row=claim()
    if row is None:
        return False
    try:
        if provider is None:
            if not getattr(settings,'AGENT_LIVE_ENABLED',False):
                raise ProofError('agent_live_disabled')
            from courses.ai_guide import environment_value
            provider=GroqProvider(api_key=environment_value('GROQ_API_KEY'),
                                  model=environment_value('GROQ_MODEL',MODEL))
        if budget is None:
            budget=LiveBudget(settings.AGENT_BUDGET_PATH,pricing_verifier=verify_pricing)
        result=run_agent(row.owner,row.profile,row.goal,provider,budget,
            lambda kind,data:emit(row.pk,row.lease,kind,data),
            lambda:not AgentRun.objects.filter(pk=row.pk,status='running',lease=row.lease,
                                              cancel_requested=False).exists())
        finish(row.pk,row.lease,result=result)
    except (ProofError,ProviderError) as error:
        code=str(error) if str(error) in SAFE_ERRORS else 'agent_failed'
        if code != 'lease_lost':
            finish(row.pk,row.lease,error=code)
    except (KeyboardInterrupt,SystemExit):
        finish(row.pk,row.lease,error='worker_interrupted')
        raise
    except Exception:
        # No traceback/payload logging. Unknown failures never repeat external I/O.
        finish(row.pk,row.lease,error='agent_failed')
    return True
