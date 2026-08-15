from django.urls import path

from . import views

app_name = "organizations"

urlpatterns = [
    path("", views.OrganizationListCreateView.as_view(), name="list-create"),
    path("<uuid:id>/", views.OrganizationDetailView.as_view(), name="detail"),
    path(
        "<uuid:org_id>/members/",
        views.OrganizationMemberListCreateView.as_view(),
        name="member-list-create",
    ),
    path(
        "<uuid:org_id>/members/<uuid:member_id>/",
        views.OrganizationMemberDetailView.as_view(),
        name="member-detail",
    ),
]
