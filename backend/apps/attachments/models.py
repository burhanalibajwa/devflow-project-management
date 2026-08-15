import os
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


def attachment_upload_path(instance, filename):
    return f"attachments/{instance.task_id}/{instance.id}_{filename}"


def validate_attachment_extension(filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in settings.ALLOWED_ATTACHMENT_EXTENSIONS:
        allowed = ", ".join(settings.ALLOWED_ATTACHMENT_EXTENSIONS)
        raise ValidationError(f"Files of type '{ext}' are not allowed. Allowed types: {allowed}")


class Attachment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey("tasks.Task", on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to=attachment_upload_path, validators=[validate_attachment_extension])
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(help_text="Size in bytes")
    content_type = models.CharField(max_length=100, blank=True, default="")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="uploaded_attachments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "attachments_attachment"
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_filename
