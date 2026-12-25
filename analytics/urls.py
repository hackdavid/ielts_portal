from django.urls import path

from . import views

app_name = "analytics"

urlpatterns = [
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("dashboard/path/", views.PathView.as_view(), name="path"),
    path("dashboard/insights/", views.InsightsView.as_view(), name="insights"),
    path("dashboard/smart/", views.SmartStartView.as_view(), name="smart_start"),
    path("dashboard/results/", views.ResultsView.as_view(), name="results"),
]
