from django.urls import path

from . import views

app_name = "tasks"

urlpatterns = [
    path("tasks/", views.TaskListCreateView.as_view(), name="list-create"),
    path("tasks/<uuid:id>/", views.TaskDetailView.as_view(), name="detail"),
    path("tasks/<uuid:id>/reorder/", views.TaskReorderView.as_view(), name="reorder"),
    path("labels/", views.TaskLabelListCreateView.as_view(), name="label-list-create"),
    path("labels/<uuid:id>/", views.TaskLabelDetailView.as_view(), name="label-detail"),
    path("sprints/", views.SprintListCreateView.as_view(), name="sprint-list-create"),
    path("sprints/<uuid:id>/", views.SprintDetailView.as_view(), name="sprint-detail"),
]
