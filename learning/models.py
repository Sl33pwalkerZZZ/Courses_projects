"""Personal learning and course drafts. Nothing here is official LMS content or progress."""
import uuid
from django.conf import settings
from django.db import models


class Source(models.Model):
    """Provenance registry. Protected lessons are referenced, never copied into fragments."""
    KINDS = ['curated', 'lesson', 'web']
    STATUSES = ['discovered', 'available', 'read', 'verified', 'unavailable']
    id = models.CharField(primary_key=True, max_length=40)
    kind = models.CharField(max_length=10)
    title = models.CharField(max_length=300)
    url = models.URLField(max_length=1000, blank=True)
    language = models.CharField(max_length=10, blank=True)
    version = models.CharField(max_length=64)
    status = models.CharField(max_length=12, default='discovered')
    # NULL owner = shared; a web result belongs to the person whose run found it.
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name='+')
    lesson = models.OneToOneField('courses.Lesson', on_delete=models.CASCADE, null=True, related_name='learning_source')
    external_processing = models.BooleanField(default=False)
    rights = models.CharField(max_length=300, blank=True)
    keywords = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    templates = models.JSONField(default=list, blank=True)
    retrieved_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(kind__in=['curated', 'lesson', 'web']), name='learning_source_kind'),
            models.CheckConstraint(condition=models.Q(status__in=['discovered', 'available', 'read', 'verified', 'unavailable']),
                                   name='learning_source_status'),
        ]


class SourceFragment(models.Model):
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name='fragments')
    ordinal = models.PositiveIntegerField()
    locator = models.CharField(max_length=200)
    text = models.TextField(max_length=3000)
    code = models.TextField(blank=True, max_length=3000)

    class Meta:
        ordering = ['ordinal']
        constraints = [models.UniqueConstraint(fields=['source', 'ordinal'], name='learning_fragment_order')]


class RunSource(models.Model):
    """What a run really found and really read."""
    run = models.ForeignKey('agent_core.AgentRun', on_delete=models.CASCADE, related_name='sources')
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name='+')
    was_read = models.BooleanField(default=False)
    excerpt = models.TextField(blank=True, max_length=9000)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['run', 'source'], name='learning_run_source')]


class LearningPlan(models.Model):
    """A PersonalLearningPath (kind=personal) or a CourseGenerationDraft (kind=course)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learning_plans')
    kind = models.CharField(max_length=10)
    client_key = models.UUIDField()
    title = models.CharField(max_length=200, blank=True)
    goal = models.CharField(max_length=500)
    language = models.CharField(max_length=2)
    level = models.CharField(max_length=20)
    minutes = models.PositiveIntegerField(help_text='Personal: per day; course: per lesson')
    brief = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=12, default='planning')
    error = models.CharField(max_length=64, blank=True)
    message = models.TextField(blank=True, max_length=4000)
    run = models.ForeignKey('agent_core.AgentRun', on_delete=models.SET_NULL, null=True, related_name='+')
    revision = models.ForeignKey('PlanRevision', on_delete=models.SET_NULL, null=True, related_name='+')
    auto_prepare = models.BooleanField(default=False)
    tutor_mode = models.CharField(max_length=10, default='suggest')
    imported_course = models.OneToOneField('courses.Course', on_delete=models.SET_NULL, null=True, related_name='ai_draft')
    import_hash = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'client_key'], name='learning_plan_client_key'),
            models.CheckConstraint(condition=models.Q(kind__in=['personal', 'course']), name='learning_plan_kind'),
            models.CheckConstraint(condition=models.Q(status__in=['planning', 'proposed', 'active', 'failed', 'archived']),
                                   name='learning_plan_status'),
            models.CheckConstraint(condition=models.Q(tutor_mode__in=['off', 'suggest', 'auto']), name='learning_tutor_mode'),
        ]


class PlanRevision(models.Model):
    """Immutable curriculum. `state` is the only field that changes."""
    plan = models.ForeignKey(LearningPlan, on_delete=models.CASCADE, related_name='revisions')
    number = models.PositiveIntegerField()
    state = models.CharField(max_length=12, default='proposed')
    origin = models.CharField(max_length=10)
    reason = models.CharField(max_length=600, blank=True)
    content = models.JSONField()
    content_hash = models.CharField(max_length=64)
    catalog = models.JSONField(default=list, blank=True)
    run = models.ForeignKey('agent_core.AgentRun', on_delete=models.SET_NULL, null=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-number']
        constraints = [
            models.UniqueConstraint(fields=['plan', 'number'], name='learning_revision_number'),
            models.CheckConstraint(condition=models.Q(state__in=['proposed', 'confirmed', 'superseded', 'declined']),
                                   name='learning_revision_state'),
        ]


class PlanUnit(models.Model):
    plan = models.ForeignKey(LearningPlan, on_delete=models.CASCADE, related_name='units')
    key = models.CharField(max_length=8)
    order = models.PositiveIntegerField()
    active = models.BooleanField(default=True)
    outline = models.JSONField()
    status = models.CharField(max_length=12, default='not_ready')
    error = models.CharField(max_length=64, blank=True)
    run = models.ForeignKey('agent_core.AgentRun', on_delete=models.SET_NULL, null=True, related_name='+')
    current = models.ForeignKey('UnitVersion', on_delete=models.SET_NULL, null=True, related_name='+')

    class Meta:
        ordering = ['order', 'pk']
        constraints = [
            models.UniqueConstraint(fields=['plan', 'key'], name='learning_unit_key'),
            models.CheckConstraint(condition=models.Q(status__in=['not_ready', 'generating', 'ready', 'error']),
                                   name='learning_unit_status'),
        ]


class UnitVersion(models.Model):
    """Immutable content. Attempts reference a version, so regeneration never rewrites history."""
    unit = models.ForeignKey(PlanUnit, on_delete=models.CASCADE, related_name='versions')
    number = models.PositiveIntegerField()
    origin = models.CharField(max_length=10)
    content = models.JSONField()
    grading = models.JSONField(help_text='Server only: never serialize for students')
    content_hash = models.CharField(max_length=64)
    run = models.ForeignKey('agent_core.AgentRun', on_delete=models.SET_NULL, null=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-number']
        constraints = [models.UniqueConstraint(fields=['unit', 'number'], name='learning_unit_version')]


class LearningSession(models.Model):
    """Personal progress; independent of Enrollment, LessonProgress and certificates."""
    unit = models.OneToOneField(PlanUnit, on_delete=models.CASCADE, related_name='session')
    position = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class TutorSuggestion(models.Model):
    session = models.ForeignKey(LearningSession, on_delete=models.CASCADE, related_name='suggestions')
    run = models.ForeignKey('agent_core.AgentRun', on_delete=models.SET_NULL, null=True, related_name='+')
    attempt = models.ForeignKey('LearningBlockAttempt', on_delete=models.SET_NULL, null=True, related_name='+')
    kind = models.CharField(max_length=16)
    origin = models.CharField(max_length=10)
    content = models.JSONField()
    grading = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['pk']
        constraints = [models.CheckConstraint(
            condition=models.Q(kind__in=['explanation', 'example', 'feedback', 'practice', 'review', 'next_step', 'path_change']),
            name='learning_suggestion_kind')]


class LearningBlockAttempt(models.Model):
    session = models.ForeignKey(LearningSession, on_delete=models.CASCADE, related_name='attempts')
    submission_id = models.UUIDField()
    version = models.ForeignKey(UnitVersion, on_delete=models.RESTRICT, null=True, related_name='attempts')
    suggestion = models.ForeignKey(TutorSuggestion, on_delete=models.RESTRICT, null=True, related_name='attempts')
    block_id = models.CharField(max_length=8)
    answer = models.JSONField()
    # NULL = free-form practice: recorded, never auto-graded.
    is_correct = models.BooleanField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['pk']
        constraints = [
            models.UniqueConstraint(fields=['session', 'submission_id'], name='learning_attempt_submission'),
            models.CheckConstraint(condition=(models.Q(version__isnull=False, suggestion__isnull=True)
                                              | models.Q(version__isnull=True, suggestion__isnull=False)),
                                   name='learning_attempt_target'),
        ]


class AgentApproval(models.Model):
    """Single-use owner confirmation bound to an action and exact content hash."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    plan = models.ForeignKey(LearningPlan, on_delete=models.CASCADE, related_name='approvals')
    action = models.CharField(max_length=20)
    content_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['plan', 'action', 'content_hash'], name='learning_approval_exact'),
            models.CheckConstraint(condition=models.Q(action__in=['confirm_plan', 'import_course']), name='learning_approval_action'),
        ]
