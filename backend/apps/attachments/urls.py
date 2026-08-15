from django.urls import path

from . import views

app_name = "attachments"

urlpatterns = [
    path(
        "tasks/<uuid:task_id>/attachments/",
        views.TaskAttachmentListCreateView.as_view(),
        name="list-create",
    ),
    path("attachments/<uuid:id>/", views.AttachmentDetailView.as_view(), name="detail"),
]
