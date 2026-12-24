"""Who may use the generator. Checked for every request and again before any work is queued."""
from django.conf import settings


def allowed(user):
    from studio.permissions import active_user, instructor
    return instructor(user) if getattr(settings, 'AGENT_STAFF_ONLY', False) else active_user(user)
