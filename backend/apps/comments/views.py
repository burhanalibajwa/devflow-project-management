from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.activity.services import log_activity
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.organizations.models import OrganizationMember
from apps.tasks.models import Task
from apps.tasks.permissions import require_project_membership

from .models import Comment
from .permissions import require_can_comment, require_can_delete_comment, require_can_edit_comment
from .serializers import CommentCreateSerializer, CommentSerializer

User = get_user_model()


class TaskCommentListCreateView(APIView):
    """
    GET  /api/tasks/{task_id}/comments/  — any org member can read
    POST /api/tasks/{task_id}/comments/  — any non-Viewer org member can comment
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, task_id):
        task = get_object_or_404(Task, id=task_id)
        require_project_membership(request.user, task.project)
        comments = Comment.objects.filter(task=task).select_related("author")
        return Response(CommentSerializer(comments, many=True).data)

    def post(self, request, task_id):
        task = get_object_or_404(Task, id=task_id)
        require_can_comment(request.user, task.project)

        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save(task=task, author=request.user)

        log_activity(
            organization=task.project.organization,
            actor=request.user,
            verb="added_comment",
            description=f'{request.user.name} commented on "{task.title}"',
            project=task.project,
            task=task,
        )

        organization = task.project.organization

        mentioned_usernames = comment.mentioned_usernames()
        if mentioned_usernames:
            mentioned_users = User.objects.filter(
                username__in=mentioned_usernames,
                organization_memberships__organization=organization,
            ).distinct()
            for mentioned_user in mentioned_users:
                notify(
                    recipient=mentioned_user,
                    actor=request.user,
                    type=Notification.Type.MENTION,
                    title="You were mentioned",
                    message=f'{request.user.name} mentioned you on "{task.title}"',
                    organization=organization,
                    project=task.project,
                    task=task,
                )

        already_notified_ids = {u.id for u in (mentioned_users if mentioned_usernames else [])}
        for recipient in {task.assignee, task.reporter}:
            if recipient and recipient.id not in already_notified_ids:
                notify(
                    recipient=recipient,
                    actor=request.user,
                    type=Notification.Type.TASK_COMMENT,
                    title="New comment on your task",
                    message=f'{request.user.name} commented on "{task.title}"',
                    organization=organization,
                    project=task.project,
                    task=task,
                )

        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class CommentDetailView(APIView):
    """
    PATCH  /api/comments/{id}/  — author only
    DELETE /api/comments/{id}/  — author, or org owner/admin
    """

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, id):
        comment = get_object_or_404(Comment, id=id)
        require_can_edit_comment(request.user, comment)

        serializer = CommentCreateSerializer(comment, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CommentSerializer(comment).data)

    def delete(self, request, id):
        comment = get_object_or_404(Comment, id=id)
        require_can_delete_comment(request.user, comment)
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
