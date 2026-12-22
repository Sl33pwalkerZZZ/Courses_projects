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
