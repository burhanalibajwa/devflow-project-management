from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.activity.services import log_activity
from apps.tasks.models import Task
from apps.tasks.permissions import require_can_write_task, require_project_membership

from .models import Attachment
from .permissions import require_can_delete_attachment
from .serializers import AttachmentSerializer


class TaskAttachmentListCreateView(APIView):
    """
    GET  /api/tasks/{task_id}/attachments/  — any org member can list
    POST /api/tasks/{task_id}/attachments/  — any non-Viewer org member uploads (multipart)
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, task_id):
        task = get_object_or_404(Task, id=task_id)
        require_project_membership(request.user, task.project)
        attachments = Attachment.objects.filter(task=task).select_related("uploaded_by")
        return Response(AttachmentSerializer(attachments, many=True).data)

    def post(self, request, task_id):
        task = get_object_or_404(Task, id=task_id)
        require_can_write_task(request.user, task.project)

        serializer = AttachmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attachment = serializer.save(task=task, uploaded_by=request.user)

        log_activity(
            organization=task.project.organization,
            actor=request.user,
            verb="uploaded_attachment",
            description=f'{request.user.name} uploaded {attachment.original_filename}',
            project=task.project,
            task=task,
        )

        return Response(AttachmentSerializer(attachment).data, status=status.HTTP_201_CREATED)


class AttachmentDetailView(APIView):
    """DELETE /api/attachments/{id}/ — uploader, project manager, or org owner/admin."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, id):
        attachment = get_object_or_404(Attachment, id=id)
        require_can_delete_attachment(request.user, attachment)
        attachment.file.delete(save=False)
        attachment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
