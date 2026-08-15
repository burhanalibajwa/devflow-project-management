from django.urls import path

from . import views

app_name = "comments"

urlpatterns = [
    path(
        "tasks/<uuid:task_id>/comments/",
        views.TaskCommentListCreateView.as_view(),
        name="list-create",
    ),
    path("comments/<uuid:id>/", views.CommentDetailView.as_view(), name="detail"),
]
