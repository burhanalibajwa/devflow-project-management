import re
import uuid

from django.conf import settings
from django.db import models

MENTION_PATTERN = re.compile(r"@([a-zA-Z0-9_.-]+)")


class Comment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey("tasks.Task", on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments"
    )
    content = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "comments_comment"
        ordering = ["created_at"]
        indexes = [models.Index(fields=["task", "created_at"])]

    def __str__(self):
        return f"Comment by {self.author} on {self.task}"

    def mentioned_usernames(self):
        """
        Returns the set of @username handles referenced in this comment.
        Phase 8 hooks into this to create mention notifications; kept as a
        plain method now so that wiring is additive, not a rewrite.
        """
        return set(MENTION_PATTERN.findall(self.content))
