"""Owner-only pilot API. No credentials or raw provider data in responses."""
from datetime import timedelta
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import AgentSession, AgentRun
from .state import event_locked


class CreateRun(serializers.Serializer):
    idempotency_key = serializers.UUIDField()
    profile = serializers.ChoiceField(choices=['architect','tutor'])
    goal = serializers.CharField(max_length=1000, allow_blank=False, trim_whitespace=True)

    def to_internal_value(self, data):
        if not isinstance(data, dict) or set(data) != set(self.fields):
            raise serializers.ValidationError({'non_field_errors':['invalid_fields']})
        return super().to_internal_value(data)


def represent(row):
    return {'id':str(row.pk),'profile':row.profile,'goal':row.goal,'status':row.status,
            'result':row.result,'error':row.error,'cancel_requested':row.cancel_requested,
            'sequence':row.sequence,'created_at':row.created_at.isoformat()}


class PrivateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request,*args,**kwargs)
        if not getattr(settings,'AGENT_RUNTIME_ENABLED',False):
            from rest_framework.exceptions import NotFound
            raise NotFound('agent_runtime_disabled')

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request,response,*args,**kwargs)
        response['Cache-Control'] = 'private, no-store'
        response['Vary'] = 'Authorization, Cookie'
        return response

    def owned(self, request, pk):
        from django.shortcuts import get_object_or_404
        return get_object_or_404(AgentRun,pk=pk,owner=request.user)


class RunList(PrivateView):
    def get(self, request):
        return Response([represent(r) for r in AgentRun.objects.filter(owner=request.user).order_by('-created_at')[:10]])

    def post(self, request):
        data = CreateRun(data=request.data);data.is_valid(raise_exception=True);v=data.validated_data
        try:
            with transaction.atomic():
                # Empty UPDATE obtains SQLite writer reservation without touching
                # any LMS/user row, before reading quotas and idempotency state.
                AgentRun.objects.filter(pk__isnull=True).update(sequence=0)
                existing = AgentRun.objects.filter(owner=request.user,idempotency_key=v['idempotency_key']).first()
                if existing:
                    if existing.profile != v['profile'] or existing.goal != v['goal']:
                        return Response({'error':'idempotency_conflict'},status=409)
                    return Response(represent(existing))
                if AgentRun.objects.filter(owner=request.user,status__in=['queued','running']).exists():
                    return Response({'error':'run_active'},status=409)
                if AgentRun.objects.filter(owner=request.user,created_at__gte=timezone.now()-timedelta(hours=1)).count() >= 5:
                    return Response({'error':'run_quota'},status=429)
                session = AgentSession.objects.create(owner=request.user)
                row = AgentRun.objects.create(session=session,owner=request.user,**v)
                event_locked(row,'run.queued')
                return Response(represent(row),status=status.HTTP_201_CREATED)
        except IntegrityError:
            return Response({'error':'run_conflict'},status=409)


class RunDetail(PrivateView):
    def get(self, request, pk):
        return Response(represent(self.owned(request,pk)))


class RunEvents(PrivateView):
    def get(self, request, pk):
        row = self.owned(request,pk)
        try:
            after = int(request.query_params.get('after','0'))
            if not 0 <= after <= 32:
                raise ValueError()
        except ValueError:
            return Response({'error':'cursor_invalid'},status=400)
        events = list(row.events.filter(sequence__gt=after).values('sequence','kind','data')[:16])
        return Response({'events':events,'next':events[-1]['sequence'] if events else after})


class RunCancel(PrivateView):
    def post(self, request, pk):
        self.owned(request,pk)
        with transaction.atomic():
            changed = AgentRun.objects.filter(pk=pk,owner=request.user,status__in=['queued','running'],cancel_requested=False).update(cancel_requested=True)
            row = self.owned(request,pk)
            if changed:
                event_locked(row,'run.cancel_requested')
                if row.status == 'queued':
                    row.status='cancelled';row.save(update_fields=['status','updated_at'])
                    event_locked(row,'run.cancelled')
        return Response(represent(row))
