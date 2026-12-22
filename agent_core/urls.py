"""Additive URL overlay used only with config.agent_runtime settings."""
from django.urls import include, path
from .views import RunList, RunDetail, RunEvents, RunCancel

urlpatterns = [
    path('api/agents/runs/',RunList.as_view()),
    path('api/agents/runs/<uuid:pk>/',RunDetail.as_view()),
    path('api/agents/runs/<uuid:pk>/events/',RunEvents.as_view()),
    path('api/agents/runs/<uuid:pk>/cancel/',RunCancel.as_view()),
    path('',include('config.urls')),
]
