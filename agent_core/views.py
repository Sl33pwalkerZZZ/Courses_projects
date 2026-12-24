"""Owner-only pilot API. No credentials or raw provider data in responses."""
from django.conf import settings
from rest_framework import serializers, permissions, status
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView
from .access import allowed
from .models import AgentRun
from .policy import MAX_EVENTS
from .service import RunRefused, cancel, enqueue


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
            'sequence':row.sequence,'created_at':row.created_at.isoformat(),'task':row.task}


class PrivateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        # Before the sign-in check: guests and students learn only that there is no generator here.
        closed = getattr(settings,'AGENT_STAFF_ONLY',False) and not allowed(request.user)
        if closed or not getattr(settings,'AGENT_RUNTIME_ENABLED',False):
            raise NotFound('agent_runtime_disabled')
        super().initial(request,*args,**kwargs)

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
            row,created = enqueue(request.user,task='chat',goal=v['goal'],key=v['idempotency_key'],profile=v['profile'])
        except RunRefused as refused:
            return Response({'error':refused.code},status=refused.status)
        return Response(represent(row),status=status.HTTP_201_CREATED if created else 200)


class RunDetail(PrivateView):
    def get(self, request, pk):
        row = self.owned(request,pk)
        data = represent(row)
        if row.task != 'chat':
            from learning.presentation import run_sources
            data['sources'] = run_sources(row)
        return Response(data)


class RunEvents(PrivateView):
    def get(self, request, pk):
        row = self.owned(request,pk)
        try:
            after = int(request.query_params.get('after','0'))
            if not 0 <= after <= MAX_EVENTS:
                raise ValueError()
        except ValueError:
            return Response({'error':'cursor_invalid'},status=400)
        events = list(row.events.filter(sequence__gt=after).values('sequence','kind','data','created_at')[:16])
        return Response({'events':events,'next':events[-1]['sequence'] if events else after})


class RunCancel(PrivateView):
    def post(self, request, pk):
        self.owned(request,pk)
        return Response(represent(cancel(request.user,pk)))
