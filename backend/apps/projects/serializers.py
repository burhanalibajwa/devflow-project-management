from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer

from .models import Project, ProjectMember

User = get_user_model()


class ProjectMemberSerializer(serializers.ModelSerializer):
    user = UserPublicSerializer(read_only=True)

    class Meta:
        model = ProjectMember
        fields = ["id", "user", "joined_at"]
        read_only_fields = fields


class ProjectSerializer(serializers.ModelSerializer):
    project_manager = UserPublicSerializer(read_only=True)
    project_manager_id = serializers.PrimaryKeyRelatedField(
        source="project_manager",
        queryset=User.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id", "organization", "team", "name", "slug", "description",
            "project_manager", "project_manager_id", "status", "priority",
            "start_date", "deadline", "member_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "organization", "slug", "created_at", "updated_at"]

    def get_member_count(self, obj):
        return obj.members.count()

    def validate(self, attrs):
        team = attrs.get("team", getattr(self.instance, "team", None))
        organization = attrs.get("organization", getattr(self.instance, "organization", None))
        if team and organization and team.organization_id != organization.id:
            raise serializers.ValidationError({"team": "Team must belong to the same organization as the project."})
        return attrs


class ProjectCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id", "organization", "team", "name", "description",
            "status", "priority", "start_date", "deadline",
        ]
        read_only_fields = ["id"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be empty.")
        return value

    def validate(self, attrs):
        team = attrs.get("team")
        organization = attrs.get("organization")
        if team and organization and team.organization_id != organization.id:
            raise serializers.ValidationError({"team": "Team must belong to the same organization."})
        return attrs


class AddProjectMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        value = value.lower().strip()
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError("No user found with this email.")
        return value
