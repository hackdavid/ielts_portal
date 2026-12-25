from django.urls import path

from . import views

app_name = "institute"

urlpatterns = [
    path("org/", views.ConsoleView.as_view(), name="console"),
    path("org/students/", views.StudentsView.as_view(), name="students"),
    path(
        "org/students/<int:user_id>/",
        views.StudentDetailView.as_view(),
        name="student_detail",
    ),
    path("org/attempts/<uuid:pk>/", views.AttemptView.as_view(), name="attempt"),
    path(
        "org/attempts/<uuid:pk>/items/<int:order>/recording/",
        views.RecordingView.as_view(),
        name="recording",
    ),
    path("org/access/", views.AccessView.as_view(), name="access"),
    path("org/access/<int:pk>/remove/", views.RevokeView.as_view(), name="revoke"),
]
