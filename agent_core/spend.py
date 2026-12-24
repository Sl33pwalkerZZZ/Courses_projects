"""Bounded MVP allowance. Disabled until the owner configures an explicit authorization.

AGENT_MVP_BUDGET = {'authorization': 'owner note/date', 'usd': 1.0, 'requests': 60}
Each attempt is reserved durably before network I/O. An unknown outcome keeps its full
ceiling for ever: nothing here refunds, resets or touches the exhausted A1 ledger.
"""
from datetime import timedelta
import json
from pathlib import Path
import time
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from .feasibility import ProofError
from .models import AgentSpend
from .providers.base import ProviderError
from .providers.pricing import PRICES, verify_pricing
from .providers.deadline import request_deadline

PROMPT_OVERHEAD = 2000  # Tokens for the provider chat template and tool framing.
MAX_USD = 5             # Hard ceiling even for a mistyped configuration.
NOT_BILLED = {429}      # As in A1, any other failure keeps its reservation as unknown usage.


def save_grant(path, name, usd, requests, *, model=None, web_search=False, usd_per_day=None):
    """Record the owner's explicit spending limit. No credential is written."""
    grant = {'enabled': True, 'budget': {'authorization': name, 'usd': usd, 'requests': requests}, 'web_search': web_search}
    if model:
        grant['model'] = model
    if usd_per_day is not None:
        if not 0 < usd_per_day <= MAX_USD:
            raise ProofError('agent_live_disabled')
        grant['usd_per_day'] = usd_per_day
    authorization(grant['budget'])  # Validates the ceiling before anything is saved.
    Path(path).write_text(json.dumps(grant, ensure_ascii=False, indent=1), encoding='utf-8')


def switch_grant(path, enabled):
    path = Path(path)
    if not path.is_file():
        return False
    grant = json.loads(path.read_text(encoding='utf-8'))
    path.write_text(json.dumps({**grant, 'enabled': enabled}, ensure_ascii=False, indent=1), encoding='utf-8')
    return True


def authorization(value=None):
    value = value or getattr(settings, 'AGENT_MVP_BUDGET', None)
    try:
        name, usd, requests = value['authorization'], value['usd'], value['requests']
        if (not isinstance(name, str) or not 3 <= len(name) <= 80 or not 0 < float(usd) <= MAX_USD
                or type(requests) is not int or not 0 < requests <= 1000):
            raise ValueError()
        return name, int(float(usd) * 10**9), requests
    except (TypeError, KeyError, ValueError):
        raise ProofError('agent_live_disabled') from None


def spent(rows):
    """(settled, uncertain) nano-USD; an unknown outcome counts with its full ceiling."""
    return (rows.filter(status='accounted').aggregate(v=Sum('cost'))['v'] or 0,
            rows.filter(status__in=['reserved', 'unknown']).aggregate(v=Sum('cost_bound'))['v'] or 0)


def usage():
    """Reserved ceilings plus settled cost for the active authorization."""
    name, cost_limit, request_limit = authorization()
    rows = AgentSpend.objects.filter(authorization=name)
    settled, open_cost = spent(rows)
    return {'authorization': name, 'requests': rows.count(), 'request_limit': request_limit,
            'cost': settled, 'uncertain': open_cost, 'cost_limit': cost_limit}


class MvpBudget:
    def __init__(self, run, policy, *, pricing_verifier=verify_pricing):
        self.run, self.policy, self.verifier = run, policy, pricing_verifier
        self.requests = self.tools = 0
        self.verified = False

    def complete(self, provider, messages, tools, *, max_output, wall_deadline, **options):
        remaining = min(provider.timeout + 5, wall_deadline - time.monotonic())
        if remaining <= 1:
            raise ProofError('proof_timeout')
        self.requests += 1
        if self.requests > self.policy.model_calls + self.policy.model_retries + self.policy.rate_limit_waits:
            raise ProofError('budget_requests')
        authorization()  # Fail closed before the public pricing page is even read.
        context, price_in, price_out = PRICES[provider.model]
        if not self.verified:
            if self.verifier(model=provider.model) != PRICES[provider.model]:
                raise ProofError('budget_pricing_changed')
            self.verified = True
        # A token is at least one byte, so payload bytes bound the prompt tokens.
        bound = min(context, len(provider.payload(messages, tools, max_output)) + PROMPT_OVERHEAD)
        row = self._reserve(provider.model, bound, max_output, bound * price_in + max_output * price_out)
        try:
            with request_deadline(remaining):
                answer = provider.complete(messages, tools, max_output=max_output, **options)
        except BaseException as error:
            status = getattr(error, 'http_status', None)
            row.status = 'not_billed' if status in NOT_BILLED else 'unknown'
            row.error = error.code if isinstance(error, ProviderError) else 'interrupted'
            row.save(update_fields=['status', 'error'])
            if isinstance(error, TimeoutError):
                raise ProviderError('provider_timeout') from None
            raise
        row.status = 'accounted'
        row.input_tokens, row.output_tokens = answer.input_tokens, answer.output_tokens
        row.cost = answer.input_tokens * price_in + answer.output_tokens * price_out
        row.save(update_fields=['status', 'input_tokens', 'output_tokens', 'cost'])
        return answer

    def _reserve(self, model, input_bound, output_bound, cost_bound):
        with transaction.atomic():
            AgentSpend.objects.filter(pk__isnull=True).update(error='')  # SQLite writer slot first.
            used = usage()
            if used['requests'] >= used['request_limit']:
                raise ProofError('budget_requests')
            if used['cost'] + used['uncertain'] + cost_bound > used['cost_limit']:
                raise ProofError('budget_cost')
            daily = getattr(settings, 'AGENT_USER_USD_PER_DAY', None)
            if daily is not None:
                today = AgentSpend.objects.filter(run__owner=self.run.owner_id, created_at__gte=timezone.now() - timedelta(days=1))
                if sum(spent(today)) + cost_bound > int(float(daily) * 10**9):
                    raise ProofError('budget_day')
            return AgentSpend.objects.create(run=self.run, authorization=used['authorization'], model=model,
                input_bound=input_bound, output_bound=output_bound, cost_bound=cost_bound)

    def tool(self):
        self.tools += 1
        if self.tools > self.policy.tool_calls:
            raise ProofError('budget_tools')


class LocalBudget:
    """Counters for the deterministic MOCK provider; it never bills and never uses the network."""
    def __init__(self, policy):
        self.policy, self.requests, self.tools = policy, 0, 0

    def complete(self, provider, messages, tools, *, max_output, wall_deadline, **options):
        self.requests += 1
        if self.requests > self.policy.model_calls + self.policy.model_retries or time.monotonic() >= wall_deadline:
            raise ProofError('budget_requests')
        return provider.complete(messages, tools, max_output=max_output, **options)

    def tool(self):
        self.tools += 1
        if self.tools > self.policy.tool_calls:
            raise ProofError('budget_tools')
