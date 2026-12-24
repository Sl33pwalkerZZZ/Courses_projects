"""Course generator API. Answers 404 while the generator is off or closed for the user."""
from django.urls import include, path
from . import views as v


def plan_routes(prefix, kind):
    root = f'{prefix}<uuid:pk>/'
    return [
        path(prefix, v.PlanList.as_view(kind=kind)),
        path(root, v.PlanDetail.as_view(kind=kind)),
        path(f'{root}archive/', v.PlanArchive.as_view(kind=kind)),
        path(f'{root}research/', v.PlanResearch.as_view(kind=kind)),
        path(f'{root}revisions/', v.PlanRevisions.as_view(kind=kind)),
        path(f'{root}confirm/', v.PlanConfirm.as_view(kind=kind)),
        path(f'{root}decline/', v.PlanDecline.as_view(kind=kind)),
        path(f'{root}prepare-all/', v.PrepareAll.as_view(kind=kind)),
        path(f'{root}units/<slug:key>/prepare/', v.UnitPrepare.as_view(kind=kind)),
    ]


urlpatterns = [
    *plan_routes('api/learning/paths/', 'personal'),
    path('api/learning/paths/<uuid:pk>/units/<slug:key>/', v.UnitDetail.as_view()),
    path('api/learning/paths/<uuid:pk>/units/<slug:key>/position/', v.UnitPosition.as_view()),
    path('api/learning/paths/<uuid:pk>/units/<slug:key>/attempts/', v.UnitAttempts.as_view()),
    path('api/learning/paths/<uuid:pk>/units/<slug:key>/complete/', v.UnitComplete.as_view()),
    path('api/learning/paths/<uuid:pk>/units/<slug:key>/tutor/', v.UnitTutor.as_view()),
    *plan_routes('api/studio/ai-courses/', 'course'),
    path('api/studio/ai-courses/<uuid:pk>/units/<slug:key>/', v.DraftUnit.as_view()),
    path('api/studio/ai-courses/<uuid:pk>/import/', v.DraftImport.as_view()),
    path('', include('agent_core.urls')),
]
