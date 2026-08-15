import uuid

from django.conf import settings
from django.db import models


def team_avatar_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"team_avatars/{instance.id}.{ext}"


class Team(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="teams"
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    team_leader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="led_teams",
    )
    avatar = models.ImageField(upload_to=team_avatar_path, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "teams_team"
        ordering = ["name"]
        unique_together = [("organization", "name")]

    def __str__(self):
        return f"{self.name} ({self.organization.name})"


class TeamMember(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_memberships"
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "teams_member"
        unique_together = [("team", "user")]
        ordering = ["-joined_at"]

    def __str__(self):
        return f"{self.user} in {self.team}"
