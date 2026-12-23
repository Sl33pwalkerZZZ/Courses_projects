import uuid
from django.conf import settings
from django.db import models


class AgentSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)


class AgentRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(AgentSession, on_delete=models.CASCADE, related_name='runs')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    idempotency_key = models.UUIDField()
    profile = models.CharField(max_length=12)
    # Server-selected policy and scope. 'chat' is the read-only A1 pilot run.
    task = models.CharField(max_length=20, default='chat')
    payload = models.JSONField(default=dict, blank=True)
    goal = models.CharField(max_length=1000)
    status = models.CharField(max_length=12, default='queued')
    result = models.TextField(blank=True)
    error = models.CharField(max_length=64, blank=True)
    cancel_requested = models.BooleanField(default=False)
    lease = models.UUIDField(null=True)
    lease_until = models.DateTimeField(null=True)
    sequence = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['owner', 'idempotency_key'], name='agent_owner_idempotency'),
            models.UniqueConstraint(fields=['owner'], condition=models.Q(status__in=['queued', 'running']), name='agent_one_active_owner'),
            models.CheckConstraint(condition=models.Q(status__in=['queued', 'running', 'succeeded', 'failed', 'cancelled']), name='agent_valid_status'),
            models.CheckConstraint(condition=models.Q(profile__in=['architect', 'tutor']), name='agent_valid_profile'),
        ]
        indexes = [models.Index(fields=['status', 'created_at'], name='agent_queue_idx')]


class AgentEvent(models.Model):
    run = models.ForeignKey(AgentRun, on_delete=models.CASCADE, related_name='events')
    sequence = models.PositiveIntegerField()
    kind = models.CharField(max_length=32)
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sequence']
        constraints = [models.UniqueConstraint(fields=['run', 'sequence'], name='agent_event_sequence')]


class AgentSpend(models.Model):
    """One durable reservation per MVP inference attempt; the A1 JSON ledger is separate."""
    run = models.ForeignKey(AgentRun, on_delete=models.SET_NULL, null=True, related_name='spend')
    authorization = models.CharField(max_length=80)
    model = models.CharField(max_length=80)
    status = models.CharField(max_length=12, default='reserved')
    input_bound = models.PositiveIntegerField()
    output_bound = models.PositiveIntegerField()
    cost_bound = models.PositiveBigIntegerField(help_text='nano-USD')
    input_tokens = models.PositiveIntegerField(null=True)
    output_tokens = models.PositiveIntegerField(null=True)
    cost = models.PositiveBigIntegerField(null=True, help_text='nano-USD')
    error = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=models.Q(status__in=['reserved', 'accounted', 'unknown', 'not_billed']), name='agent_spend_status')]
        indexes = [models.Index(fields=['authorization', 'status'], name='agent_spend_idx')]
