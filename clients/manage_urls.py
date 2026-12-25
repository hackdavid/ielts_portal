from django.urls import path

from . import manage

app_name = "manage"

urlpatterns = [
    path("manage/", manage.OverviewView.as_view(), name="overview"),
    path("manage/clients/new/", manage.OnboardView.as_view(), name="onboard"),
    path("manage/clients/<int:pk>/", manage.ClientView.as_view(), name="client"),
    path("manage/clients/<int:pk>/open/", manage.OpenClientView.as_view(), name="open"),
    path("manage/leave/", manage.LeaveClientView.as_view(), name="leave"),
]
