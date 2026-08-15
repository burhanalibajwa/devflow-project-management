from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.DashboardStatsView.as_view(), name="stats"),
]
