from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("", views.ProjectListCreateView.as_view(), name="list-create"),
    path("<uuid:id>/", views.ProjectDetailView.as_view(), name="detail"),
    path(
        "<uuid:project_id>/members/",
        views.ProjectMemberListCreateView.as_view(),
        name="member-list-create",
    ),
    path(
        "<uuid:project_id>/members/<uuid:member_id>/",
        views.ProjectMemberDetailView.as_view(),
        name="member-detail",
    ),
]
