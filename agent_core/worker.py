"""Single SQLite pilot worker; no retry of interrupted inference."""
from contextlib import contextmanager
import os
from pathlib import Path
from django.conf import settings
from .feasibility import ProofError
from .live_budget import LiveBudget
from .locks import try_lock, unlock
from .models import AgentRun
from .policy import POLICIES
from .providers.base import ProviderError
from .providers.groq import GroqProvider, MODEL
from .providers.openai import MODELS as OPENAI_MODELS, OpenAIProvider
from .providers.pricing import verify_pricing
from .runner import run_agent
from .state import claim, emit, finish

SAFE_ERRORS = {'run_cancelled','lease_lost','tool_denied','tool_arguments','tool_limit',
    'tool_result_limit','iteration_limit','answer_invalid','context_limit','agent_access_denied',
    'provider_timeout','provider_network','provider_auth','provider_denied','provider_protocol',
    'provider_rate_limited','provider_quota','provider_http','provider_model_unavailable','provider_response_limit',
    'budget_busy','budget_usage_uncertain','budget_cost','budget_day','budget_output','budget_requests',
    'budget_tools','budget_pricing_unverified','budget_pricing_changed','worker_interrupted',
    'agent_live_disabled','provider_not_configured','provider_bad_request','provider_context_limit','proof_timeout','run_scope_invalid'}


@contextmanager
def worker_lock():
    path = Path(settings.AGENT_WORKER_LOCK)
    if not path.is_absolute():
        raise ProofError('worker_lock_configuration')
    fd = os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    locked=False
    try:
        locked=try_lock(fd)
        if not locked:
            raise ProofError('worker_busy')
        yield
    finally:
        if locked:
            unlock(fd)
        os.close(fd)


def live_provider(row):
    """Course-generator tasks use the separately authorized MVP allowance, never the A1 ledger."""
    if not getattr(settings,'AGENT_LIVE_ENABLED',False):
        raise ProofError('agent_live_disabled')
    from courses.ai_guide import environment_value
    if row.task=='chat':
        return (GroqProvider(api_key=environment_value('GROQ_API_KEY'),model=environment_value('GROQ_MODEL',MODEL)),
                LiveBudget(settings.AGENT_BUDGET_PATH,pricing_verifier=verify_pricing))
    from .spend import MvpBudget, authorization
    authorization()
    policy=POLICIES[row.task]
    # Curricula and lessons use the stronger generation model; the Tutor chat stays on Groq.
    model=(getattr(settings,'AGENT_MVP_MODEL',MODEL) if row.task=='tutor_help'
           else settings.AGENT_GENERATION_MODEL)
    if model in OPENAI_MODELS:
        provider=OpenAIProvider(api_key=environment_value('OPENAI_API_KEY'),model=model,policy=policy)
    else:
        provider=GroqProvider(api_key=environment_value('GROQ_API_KEY'),model=model,timeout=45,policy=policy)
    return provider,MvpBudget(row,policy)


def process_one(*, provider=None, budget=None):
    """Caller MUST hold worker_lock for the process lifetime. Inject mocks only in QA.

    budget may be a class built per run from its policy (LocalBudget).
    """
    row=claim()
    if row is None:
        return False
    try:
        if provider is None:
            provider,budget=live_provider(row)
        elif isinstance(budget,type):
            budget=budget(POLICIES[row.task])
        task=None
        if row.task!='chat':
            from learning.tasks import build_task
            task=build_task(row,external=getattr(provider,'label','')!='mock',origin=getattr(provider,'label','unknown'))
        result=run_agent(row.owner,row.profile,row.goal,provider,budget,
            lambda kind,data:emit(row.pk,row.lease,kind,data),
            lambda:not AgentRun.objects.filter(pk=row.pk,status='running',lease=row.lease,
                                              cancel_requested=False).exists(),task=task)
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
