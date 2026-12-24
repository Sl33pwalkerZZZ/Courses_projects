"""Owner-only learning API. The same plan endpoints serve students and, separately, instructors."""
import uuid

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from agent_core.service import RunRefused
from agent_core.views import PrivateView, represent
from studio.permissions import instructor

from . import engine, importer, jobs, plans
from .models import LearningBlockAttempt, LearningPlan
from .presentation import capabilities, draft_unit_data, plan_data, plan_summary, suggestion_data, unit_data
from .protocol import LANGUAGES, LEVELS, MAX_UNITS, ProtocolError, media_of, unit_content
from .sources import KINDS as SOURCE_KINDS, Source


class Closed(serializers.Serializer):
    """Unknown fields are refused, so a client cannot suggest owners, roles or internal state."""
    def to_internal_value(self, data):
        if not isinstance(data, dict) or set(data) - set(self.fields):
            raise serializers.ValidationError({'non_field_errors': ['invalid_fields']})
        return super().to_internal_value(data)


class PersonalRequest(Closed):
    goal = serializers.CharField(min_length=3, max_length=500)
    minutes = serializers.IntegerField(min_value=5, max_value=480)
    level = serializers.ChoiceField(choices=LEVELS)
    language = serializers.ChoiceField(choices=LANGUAGES)
    sources = serializers.ListField(child=serializers.ChoiceField(choices=SOURCE_KINDS), min_length=1, max_length=3,
                                    required=False, default=list(SOURCE_KINDS))
    notes = serializers.CharField(max_length=500, allow_blank=True, required=False, default='')
    idempotency_key = serializers.UUIDField()


class CourseRequest(PersonalRequest):
    audience = serializers.CharField(max_length=300)
    objectives = serializers.CharField(max_length=1000, allow_blank=True, required=False, default='')
    lessons = serializers.IntegerField(min_value=1, max_value=MAX_UNITS)


class RevisionEdit(Closed):
    base_number = serializers.IntegerField(min_value=1)
    keys = serializers.ListField(child=serializers.CharField(max_length=8, allow_null=True), max_length=MAX_UNITS)
    curriculum = serializers.JSONField()


class Exact(Closed):
    number = serializers.IntegerField(min_value=1)
    content_hash = serializers.RegexField(r'^[0-9a-f]{64}$')


class RunKey(Closed):
    idempotency_key = serializers.UUIDField()


class AttemptRequest(Closed):
    submission_id = serializers.UUIDField()
    block_id = serializers.CharField(max_length=8)
    version = serializers.IntegerField(min_value=1)
    suggestion = serializers.IntegerField(min_value=1, required=False, allow_null=True, default=None)
    answer = serializers.JSONField()


class TutorRequest(RunKey):
    attempt = serializers.IntegerField(min_value=1, required=False, allow_null=True, default=None)
    message = serializers.CharField(max_length=800, allow_blank=True, required=False, default='')


class ContentEdit(Closed):
    version = serializers.IntegerField(min_value=1)
    content = serializers.JSONField()


class ImportRequest(Closed):
    content_hash = serializers.RegexField(r'^[0-9a-f]{64}$')
    direction = serializers.IntegerField(min_value=1)
    enrollment_mode = serializers.ChoiceField(choices=['approval', 'open'])
    confirm = serializers.BooleanField()

    def validate_confirm(self, value):
        if value is not True:
            raise serializers.ValidationError('explicit confirmation required')
        return value


def valid(serializer, request):
    form = serializer(data=request.data)
    form.is_valid(raise_exception=True)
    return form.validated_data


class LearningView(PrivateView):
    kind = 'personal'

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if self.kind == 'course' and not instructor(request.user):
            raise PermissionDenied('Instructor access required.')

    def handle_exception(self, exc):
        if isinstance(exc, RunRefused):
            return self.refuse(exc.code, exc.status)
        if isinstance(exc, plans.PlanConflict):
            return self.refuse(exc.code, 409)
        if isinstance(exc, ProtocolError):
            return self.refuse(exc.code, 400, exc.details)
        return super().handle_exception(exc)

    @staticmethod
    def refuse(code, status, details=()):
        return Response({'error': code, 'details': list(details)[:12]}, status=status)

    def plans(self):
        return LearningPlan.objects.filter(owner=self.request.user, kind=self.kind).exclude(status='archived')

    def plan(self, pk):
        return get_object_or_404(self.plans(), pk=pk)

    def unit(self, pk, key):
        return get_object_or_404(self.plan(pk).units.filter(active=True).select_related('plan', 'current'), key=key)


class PlanList(LearningView):
    def get(self, request):
        return Response({'plans': [plan_summary(p) for p in self.plans()[:50]], 'capabilities': capabilities()})

    def post(self, request):
        data = dict(valid(CourseRequest if self.kind == 'course' else PersonalRequest, request))
        key = data.pop('idempotency_key')
        core = {k: data.pop(k) for k in ('goal', 'minutes', 'level', 'language')}
        with transaction.atomic():
            plans.writer()
            plan = LearningPlan.objects.filter(owner=request.user, client_key=key).first()
            if plan is None:
                if self.plans().count() >= 50:
                    raise plans.PlanConflict('plan_limit')
                plan = LearningPlan.objects.create(owner=request.user, kind=self.kind, client_key=key, brief=data, **core)
                jobs.start_plan(plan, uuid.uuid5(key, 'plan'))
                status = 201
            elif plan.kind != self.kind or plan.brief != data or any(getattr(plan, k) != v for k, v in core.items()):
                raise plans.PlanConflict('idempotency_conflict')
            else:
                status = 200
        plan.refresh_from_db()
        return Response(plan_data(plan), status=status)


class PlanDetail(LearningView):
    def get(self, request, pk):
        return Response(plan_data(self.plan(pk)))

    def patch(self, request, pk):
        class Settings(Closed):
            tutor_mode = serializers.ChoiceField(choices=['off', 'suggest', 'auto'])
        plan = self.plan(pk)
        LearningPlan.objects.filter(pk=plan.pk).update(**valid(Settings, request))
        return Response(plan_data(self.plan(pk)))


class PlanArchive(LearningView):
    def post(self, request, pk):
        # Attempts and imported courses are preserved; the plan only leaves the lists.
        self.plans().filter(pk=pk).update(status='archived', auto_prepare=False)
        return Response({'archived': True})


class PlanResearch(LearningView):
    """Research again with a changed goal, level or time. The confirmed revision stays active meanwhile."""
    def post(self, request, pk):
        plan = self.plan(pk)
        data = dict(valid(CourseRequest if self.kind == 'course' else PersonalRequest, request))
        key = data.pop('idempotency_key')
        core = {k: data.pop(k) for k in ('goal', 'minutes', 'level', 'language')}
        with transaction.atomic():
            plans.writer()
            plan.refresh_from_db()
            if plan.imported_course_id:
                raise plans.PlanConflict('already_imported')
            if plan.status == 'planning':
                raise RunRefused('run_active', 409)
            if plan.revision_id:
                raise plans.PlanConflict('already_confirmed')
            for name, value in {**core, 'brief': data}.items():
                setattr(plan, name, value)
            plan.save()
            jobs.start_plan(plan, key)
        return Response(plan_data(self.plan(pk)))


class PlanRevisions(LearningView):
    def post(self, request, pk):
        plan = self.plan(pk)
        data = valid(RevisionEdit, request)
        plans.edit(plan, data['base_number'], data['curriculum'], data['keys'])
        return Response(plan_data(self.plan(pk)))


class PlanConfirm(LearningView):
    def post(self, request, pk):
        plan = self.plan(pk)
        data = valid(Exact, request)
        if plan.imported_course_id:
            raise plans.PlanConflict('already_imported')
        applied = plans.confirm(plan, data['number'], data['content_hash'])
        notice = ''
        if applied and not plan.units.filter(current__isnull=False).exists():
            # The first lesson is part of the confirmed scenario; later lessons are requested explicitly.
            first = jobs.next_unit(plan)
            try:
                jobs.start_unit(first, uuid.uuid5(plan.client_key, f'first:{data["content_hash"]}'))
            except RunRefused as refused:
                notice = refused.code
        return Response({**plan_data(self.plan(pk)), 'applied': applied, 'notice': notice})


class PlanDecline(LearningView):
    def post(self, request, pk):
        plan = self.plan(pk)
        plans.decline(plan, valid(Exact, request)['number'])
        return Response(plan_data(self.plan(pk)))


class PrepareAll(LearningView):
    def post(self, request, pk):
        jobs.start_all(self.plan(pk))
        return Response(plan_data(self.plan(pk)), status=202)

    def delete(self, request, pk):
        jobs.stop_all(self.plan(pk))
        return Response(plan_data(self.plan(pk)))


class UnitPrepare(LearningView):
    def post(self, request, pk, key):
        unit = self.unit(pk, key)
        if unit.plan.imported_course_id:
            raise plans.PlanConflict('already_imported')
        run = jobs.start_unit(unit, valid(RunKey, request)['idempotency_key'])
        return Response(represent(run), status=202)


class UnitDetail(LearningView):
    def get(self, request, pk, key):
        return Response(unit_data(self.unit(pk, key)))


class UnitPosition(LearningView):
    def post(self, request, pk, key):
        class Position(Closed):
            position = serializers.IntegerField(min_value=0, max_value=30)
        engine.move(self.unit(pk, key), valid(Position, request)['position'])
        return Response({'saved': True})


class UnitAttempts(LearningView):
    def post(self, request, pk, key):
        unit = self.unit(pk, key)
        data = valid(AttemptRequest, request)
        row, created = engine.attempt(unit, block_id=data['block_id'], answer=data['answer'], version=data['version'],
                                      submission_id=data['submission_id'], suggestion_id=data['suggestion'])
        run = jobs.trigger_tutor(row, engine.STRUGGLING) if created else None
        return Response({**engine.feedback(row), 'progress': engine.progress(unit), 'tutor_run': str(run.pk) if run else None},
                        status=201 if created else 200)


class UnitComplete(LearningView):
    def post(self, request, pk, key):
        engine.complete(self.unit(pk, key))
        return Response(unit_data(self.unit(pk, key)))


class UnitTutor(LearningView):
    def post(self, request, pk, key):
        unit = self.unit(pk, key)
        data = valid(TutorRequest, request)
        attempt = None
        if data['attempt'] is not None:
            attempt = get_object_or_404(LearningBlockAttempt, pk=data['attempt'], session__unit=unit)
        run, created = jobs.start_tutor(unit, data['idempotency_key'], attempt=attempt, message=data['message'])
        return Response(represent(run), status=202 if created else 200)


class DraftUnit(LearningView):
    kind = 'course'

    def get(self, request, pk, key):
        return Response(draft_unit_data(self.unit(pk, key)))

    def put(self, request, pk, key):
        """An instructor edit is a new version; it keeps previous versions and their provenance."""
        self.unit(pk, key)
        data = valid(ContentEdit, request)
        with transaction.atomic():
            plans.writer()
            unit = self.unit(pk, key)
            if unit.plan.imported_course_id:
                raise plans.PlanConflict('already_imported')
            if unit.current_id is None or unit.current.number != data['version'] or unit.status == 'generating':
                raise plans.PlanConflict('unit_changed')
            # Editing may keep or remove already verified references, never add unknown ones.
            allowed = {i for v in unit.versions.all() for i in v.content['sources']}
            excerpts = {s.pk: '\n'.join(f.text for f in s.fragments.all())
                        for s in Source.objects.filter(pk__in=allowed).prefetch_related('fragments')}
            media = {i: item for v in unit.versions.all() for i, item in media_of(v.content).items()}
            content, grading = unit_content(data['content'], excerpts=excerpts, media=media, trusted_author=True)
            plans.save_unit(unit, content, grading, origin='edit')
        return Response(draft_unit_data(self.unit(pk, key)))


class DraftImport(LearningView):
    kind = 'course'

    def get(self, request, pk):
        return Response(importer.preview(self.plan(pk)))

    def post(self, request, pk):
        data = dict(valid(ImportRequest, request))
        plan = self.plan(pk)
        try:
            course, created = importer.import_course(plan, data['content_hash'], {
                'direction': data['direction'], 'enrollment_mode': data['enrollment_mode'], 'level': plan.level})
        except IntegrityError:
            raise plans.PlanConflict('import_conflict') from None
        return Response({'course': course.pk, 'slug': course.slug, 'created': created, 'is_published': course.is_published},
                        status=201 if created else 200)
