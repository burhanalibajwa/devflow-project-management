from django.urls import path

from . import views

app_name = "teams"

urlpatterns = [
    path("", views.TeamListCreateView.as_view(), name="list-create"),
    path("<uuid:id>/", views.TeamDetailView.as_view(), name="detail"),
    path(
        "<uuid:team_id>/members/",
        views.TeamMemberListCreateView.as_view(),
        name="member-list-create",
    ),
    path(
        "<uuid:team_id>/members/<uuid:member_id>/",
        views.TeamMemberDetailView.as_view(),
        name="member-detail",
    ),
]
