import uuid

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Type(models.TextChoices):
        TASK_ASSIGNED = "TASK_ASSIGNED", "Task Assigned"
        PROJECT_MEMBER_ADDED = "PROJECT_MEMBER_ADDED", "Added to Project"
        TEAM_MEMBER_ADDED = "TEAM_MEMBER_ADDED", "Added to Team"
        MENTION = "MENTION", "Mentioned in Comment"
        TASK_COMMENT = "TASK_COMMENT", "New Comment on Task"
        TASK_STATUS_CHANGED = "TASK_STATUS_CHANGED", "Task Status Changed"
        TASK_DEADLINE_APPROACHING = "TASK_DEADLINE_APPROACHING", "Task Deadline Approaching"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    type = models.CharField(max_length=30, choices=Type.choices)
    title = models.CharField(max_length=150)
    message = models.CharField(max_length=500)

    # Lightweight "related_object" links — whichever apply for this
    # notification type. Kept as direct FKs (rather than a generic FK)
    # since every event we notify about traces back to an org/project/task.
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    task = models.ForeignKey(
        "tasks.Task", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications_notification"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read", "-created_at"])]

    def __str__(self):
        return f"{self.title} -> {self.recipient}"
