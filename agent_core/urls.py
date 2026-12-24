"""Agent runs API, included by learning.urls."""
from django.urls import path
from .views import RunList, RunDetail, RunEvents, RunCancel

urlpatterns = [
    path('api/agents/runs/',RunList.as_view()),
    path('api/agents/runs/<uuid:pk>/',RunDetail.as_view()),
    path('api/agents/runs/<uuid:pk>/events/',RunEvents.as_view()),
    path('api/agents/runs/<uuid:pk>/cancel/',RunCancel.as_view()),
]
