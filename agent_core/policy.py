"""Server-owned bounds and capabilities for every kind of run. Never model-selected."""
from dataclasses import dataclass

from django.conf import settings


def course_test_quotas_disabled(task):
    return task in ('course_plan', 'course_unit') and getattr(settings, 'LEARNING_COURSE_TEST_NO_QUOTAS', False)


@dataclass(frozen=True)
class RunPolicy:
    profile: str
    model_calls: int = 8
    tool_calls: int = 12
    wall_seconds: int = 300
    max_output: int = 3500
    context_bytes: int = 24000
    tool_result_bytes: int = 9000
    answer_chars: int = 4000
    reminders: int = 3           # Text instead of the required submission tool.
    model_retries: int = 1       # Shared retry allowance per model step.
    retry_network: bool = False
    rate_limit_waits: int = 3    # HTTP 429 is not billed; the wait is bounded by the wall clock.
    submission_tool: str | None = None  # Reserve the last two steps for submission and correction.

    @property
    def lease_seconds(self):
        return self.wall_seconds + 30


# A full lesson in Russian or Kazakh takes 5-8 thousand tokens and about two minutes.
# Research of tools, pages and visuals needs more steps than the submission and its corrections alone.
PLAN = {'retry_network': True, 'submission_tool': 'propose_curriculum', 'model_calls': 12, 'tool_calls': 16, 'wall_seconds': 480,
        'context_bytes': 70000, 'tool_result_bytes': 16000}
UNIT = {'retry_network': True, 'submission_tool': 'submit_unit', 'model_calls': 14, 'tool_calls': 20, 'max_output': 8000,
        'wall_seconds': 600, 'context_bytes': 90000, 'tool_result_bytes': 16000}
# 'chat' is the unchanged A1 pilot policy; the others belong to the course generator.
POLICIES = {
    'chat': RunPolicy('', model_calls=3, tool_calls=4, wall_seconds=60, max_output=600,
                      context_bytes=6000, tool_result_bytes=4000, model_retries=0, rate_limit_waits=0, reminders=0),
    'path_plan': RunPolicy('architect', **PLAN),
    'path_unit': RunPolicy('architect', **UNIT),
    'course_plan': RunPolicy('architect', **PLAN),
    'course_unit': RunPolicy('architect', **UNIT),
    'tutor_help': RunPolicy('tutor', max_output=2000, wall_seconds=240),
}
MAX_EVENTS = 160

# Only these labels may appear in persisted events.
TOOL_NAMES = frozenset({
    'unknown', 'search_published_courses', 'read_authorized_lesson_excerpt', 'get_my_learning_context',
    'get_learning_brief', 'search_sources', 'read_source', 'search_web', 'find_ai_tools', 'search_images', 'search_videos',
    'propose_curriculum',
    'get_unit_brief', 'submit_unit', 'get_current_unit', 'get_practice_attempt', 'offer_explanation',
    'offer_practice', 'suggest_review', 'suggest_next_step', 'propose_path_change',
})
