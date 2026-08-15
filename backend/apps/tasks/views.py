from django.db import transaction
from django.shortcuts import get_object_or_404
from django_filters import rest_framework as django_filters
from rest_framework import filters, generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.activity.services import log_activity
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.organizations.permissions import require_not_viewer
from apps.projects.permissions import require_can_manage_project

from .models import Sprint, Task, TaskLabel
from .permissions import require_can_delete_task, require_can_write_task, require_project_membership
from .serializers import (
    SprintCreateSerializer,
    SprintSerializer,
    TaskCreateSerializer,
    TaskDetailSerializer,
    TaskLabelSerializer,
    TaskListSerializer,
    TaskReorderSerializer,
    TaskUpdateSerializer,
)


class TaskFilterSet(django_filters.FilterSet):
    due_before = django_filters.DateFilter(field_name="due_date", lookup_expr="lte")
    due_after = django_filters.DateFilter(field_name="due_date", lookup_expr="gte")
    organization = django_filters.UUIDFilter(field_name="project__organization_id")

    class Meta:
        model = Task
        fields = ["project", "status", "priority", "assignee", "labels", "sprint"]


class TaskListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/tasks/?project=&status=&priority=&assignee=&labels=&search=&ordering=
    POST /api/tasks/  — any non-Viewer org member creates a task
    """

    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [django_filters.DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = TaskFilterSet
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "updated_at", "due_date", "priority", "position"]
    ordering = ["status", "position"]

    def get_queryset(self):
        return (
            Task.objects.filter(project__organization__members__user=self.request.user)
            .distinct()
            .select_related("project", "assignee", "reporter")
            .prefetch_related("labels")
        )

    def get_serializer_class(self):
        return TaskCreateSerializer if self.request.method == "POST" else TaskListSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        project = serializer.validated_data["project"]
        require_can_write_task(request.user, project)

        # New tasks land at the end of their status column.
        last_position = (
            Task.objects.filter(project=project, status=serializer.validated_data.get("status", Task.Status.TODO))
            .count()
        )
        task = serializer.save(reporter=request.user, position=last_position)

        log_activity(
            organization=project.organization,
            actor=request.user,
            verb="created_task",
            description=f'{request.user.name} created task "{task.title}"',
            project=project,
            task=task,
        )

        if task.assignee:
            notify(
                recipient=task.assignee,
                actor=request.user,
                type=Notification.Type.TASK_ASSIGNED,
                title="New task assigned",
                message=f'{request.user.name} assigned you "{task.title}"',
                organization=project.organization,
                project=project,
                task=task,
            )

        output = TaskDetailSerializer(task)
        return Response(output.data, status=status.HTTP_201_CREATED)


class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/tasks/{id}/  — any org member can view
    PATCH  /api/tasks/{id}/  — any non-Viewer org member can edit
    DELETE /api/tasks/{id}/  — manager/admin/owner only
    """

    queryset = Task.objects.select_related("project", "assignee", "reporter").prefetch_related("labels")
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "id"

    def get_serializer_class(self):
        return TaskUpdateSerializer if self.request.method in ("PATCH", "PUT") else TaskDetailSerializer

    def get_object(self):
        task = super().get_object()
        require_project_membership(self.request.user, task.project)
        return task

    def update(self, request, *args, **kwargs):
        task = self.get_object()
        require_can_write_task(request.user, task.project)

        old_status = task.status
        old_assignee_id = task.assignee_id

        serializer = self.get_serializer(task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        task.refresh_from_db()

        organization = task.project.organization

        if task.status != old_status:
            log_activity(
                organization=organization,
                actor=request.user,
                verb="changed_status",
                description=(
                    f'{request.user.name} changed status on "{task.title}": '
                    f"{old_status} \u2192 {task.status}"
                ),
                project=task.project,
                task=task,
            )
            for recipient in {task.assignee, task.reporter}:
                if recipient:
                    notify(
                        recipient=recipient,
                        actor=request.user,
                        type=Notification.Type.TASK_STATUS_CHANGED,
                        title="Task status changed",
                        message=f'"{task.title}" moved to {task.status.replace("_", " ").title()}',
                        organization=organization,
                        project=task.project,
                        task=task,
                    )

        if task.assignee_id and task.assignee_id != old_assignee_id:
            log_activity(
                organization=organization,
                actor=request.user,
                verb="assigned_task",
                description=f'{request.user.name} assigned "{task.title}" to {task.assignee.name}',
                project=task.project,
                task=task,
            )
            notify(
                recipient=task.assignee,
                actor=request.user,
                type=Notification.Type.TASK_ASSIGNED,
                title="New task assigned",
                message=f'{request.user.name} assigned you "{task.title}"',
                organization=organization,
                project=task.project,
                task=task,
            )

        return Response(TaskDetailSerializer(task).data)

    def perform_destroy(self, instance):
        require_can_delete_task(self.request.user, instance.project)
        instance.delete()


class TaskReorderView(APIView):
    """
    POST /api/tasks/{id}/reorder/
    Body: {"status": "IN_PROGRESS", "position": 2}

    Drives the Kanban drag-and-drop: moves a task to a (possibly new)
    status column at a specific index, and renumbers every other task in
    the source and destination columns so `position` stays dense (0..n-1)
    within each column. All updates happen inside one transaction so the
    board is never left in an inconsistent order.
    """

    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, id):
        task = get_object_or_404(Task.objects.select_for_update(), id=id)
        require_can_write_task(request.user, task.project)

        serializer = TaskReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        new_position = serializer.validated_data["position"]

        old_status = task.status
        project = task.project

        if old_status == new_status:
            self._reorder_within_column(project, old_status, task, new_position)
        else:
            self._move_between_columns(project, task, old_status, new_status, new_position)
            log_activity(
                organization=project.organization,
                actor=request.user,
                verb="changed_status",
                description=(
                    f'{request.user.name} moved "{task.title}": {old_status} \u2192 {new_status}'
                ),
                project=project,
                task=task,
            )
            for recipient in {task.assignee, task.reporter}:
                if recipient:
                    notify(
                        recipient=recipient,
                        actor=request.user,
                        type=Notification.Type.TASK_STATUS_CHANGED,
                        title="Task status changed",
                        message=f'"{task.title}" moved to {new_status.replace("_", " ").title()}',
                        organization=project.organization,
                        project=project,
                        task=task,
                    )

        task.refresh_from_db()
        return Response(TaskDetailSerializer(task).data)

    @staticmethod
    def _reorder_within_column(project, column_status, task, new_position):
        siblings = list(
            Task.objects.filter(project=project, status=column_status)
            .exclude(id=task.id)
            .order_by("position")
        )
        insert_at = min(new_position, len(siblings))
        siblings.insert(insert_at, task)
        for index, sibling in enumerate(siblings):
            if sibling.id == task.id:
                continue
            if sibling.position != index:
                Task.objects.filter(id=sibling.id).update(position=index)
        task.position = insert_at
        task.save(update_fields=["position", "updated_at"])

    @staticmethod
    def _move_between_columns(project, task, old_status, new_status, new_position):
        # Close the gap left behind in the old column.
        old_siblings = Task.objects.filter(project=project, status=old_status).exclude(id=task.id).order_by("position")
        for index, sibling in enumerate(old_siblings):
            if sibling.position != index:
                Task.objects.filter(id=sibling.id).update(position=index)

        # Make room in the destination column, then drop the task in.
        new_siblings = list(Task.objects.filter(project=project, status=new_status).order_by("position"))
        insert_at = min(new_position, len(new_siblings))
        new_siblings.insert(insert_at, task)
        for index, sibling in enumerate(new_siblings):
            if sibling.id == task.id:
                continue
            if sibling.position != index:
                Task.objects.filter(id=sibling.id).update(position=index)

        task.status = new_status
        task.position = insert_at
        task.save(update_fields=["status", "position", "completed_at", "updated_at"])


class TaskLabelListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/labels/?organization={id}  — labels available to attach to tasks
    POST /api/labels/                    — any non-Viewer org member can create a label
    """

    serializer_class = TaskLabelSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [django_filters.DjangoFilterBackend]
    filterset_fields = ["organization"]

    def get_queryset(self):
        return TaskLabel.objects.filter(organization__members__user=self.request.user).distinct()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        organization = serializer.validated_data["organization"]
        require_not_viewer(request.user, organization)

        label = serializer.save()
        return Response(TaskLabelSerializer(label).data, status=status.HTTP_201_CREATED)


class TaskLabelDetailView(APIView):
    """DELETE /api/labels/{id}/ — any non-Viewer org member can remove an unused label."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, id):
        label = get_object_or_404(TaskLabel, id=id)
        require_not_viewer(request.user, label.organization)
        label.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SprintListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/sprints/?project={id}  — any org member can list
    POST /api/sprints/                — project manager or org owner/admin creates a sprint
    """

    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [django_filters.DjangoFilterBackend]
    filterset_fields = ["project", "status"]

    def get_queryset(self):
        return Sprint.objects.filter(
            project__organization__members__user=self.request.user
        ).distinct().select_related("project")

    def get_serializer_class(self):
        return SprintCreateSerializer if self.request.method == "POST" else SprintSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        project = serializer.validated_data["project"]
        require_can_manage_project(request.user, project)

        sprint = serializer.save()
        return Response(SprintSerializer(sprint).data, status=status.HTTP_201_CREATED)


class SprintDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/sprints/{id}/  — any org member can view
    PATCH  /api/sprints/{id}/  — project manager or org owner/admin
    DELETE /api/sprints/{id}/  — project manager or org owner/admin
    """

    queryset = Sprint.objects.select_related("project")
    serializer_class = SprintSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "id"

    def get_object(self):
        sprint = super().get_object()
        require_project_membership(self.request.user, sprint.project)
        return sprint

    def perform_update(self, serializer):
        sprint = self.get_object()
        require_can_manage_project(self.request.user, sprint.project)
        serializer.save()

    def perform_destroy(self, instance):
        require_can_manage_project(self.request.user, instance.project)
        instance.delete()
