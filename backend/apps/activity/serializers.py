from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer

from .models import ActivityLog


class ActivityLogSerializer(serializers.ModelSerializer):
    actor = UserPublicSerializer(read_only=True)

    class Meta:
        model = ActivityLog
        fields = ["id", "organization", "project", "task", "actor", "verb", "description", "created_at"]
        read_only_fields = fields
