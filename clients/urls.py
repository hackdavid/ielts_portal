from django.urls import path, re_path
from django.views.generic import RedirectView

from . import views

app_name = "clients"

urlpatterns = [
    path("client/", views.ConsoleView.as_view(), name="console"),
    path("client/students/", views.StudentsView.as_view(), name="students"),
    path(
        "client/students/<int:user_id>/",
        views.StudentDetailView.as_view(),
        name="student_detail",
    ),
    path(
        "client/students/<int:user_id>/practice/",
        views.RuleView.as_view(),
        name="student_rule",
    ),
    path("client/mocks/", views.MocksView.as_view(), name="mocks"),
    path("client/mocks/new/", views.MockBuildView.as_view(), name="mock_new"),
    path("client/mocks/<int:pk>/", views.MockView.as_view(), name="mock"),
    path("client/mocks/<int:pk>/edit/", views.MockEditView.as_view(), name="mock_edit"),
    path("client/questions/<uuid:pk>/", views.QuestionView.as_view(), name="question"),
    path("client/assign/", views.AssignView.as_view(), name="assign"),
    path(
        "client/assign/<int:pk>/remove/", views.UnassignView.as_view(), name="unassign"
    ),
    path("client/results/", views.ResultsView.as_view(), name="results"),
    path("client/attempts/<uuid:pk>/", views.AttemptView.as_view(), name="attempt"),
    path(
        "client/attempts/<uuid:pk>/items/<int:order>/recording/",
        views.RecordingView.as_view(),
        name="recording",
    ),
    path("client/access/", views.AccessView.as_view(), name="access"),
    path("client/access/<int:pk>/remove/", views.RevokeView.as_view(), name="revoke"),
    path("client/settings/", views.SettingsView.as_view(), name="settings"),
    path("client/practice/", views.RuleView.as_view(), name="default_rule"),
    # Old addresses
    re_path(r"^org/(?P<rest>.*)$", RedirectView.as_view(url="/client/%(rest)s")),
]
