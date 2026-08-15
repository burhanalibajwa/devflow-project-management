from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer

from .models import Sprint, Task, TaskLabel

User = get_user_model()


class TaskLabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskLabel
        fields = ["id", "organization", "name", "color"]
        read_only_fields = ["id"]


class TaskListSerializer(serializers.ModelSerializer):
    """Lightweight representation used for Kanban board / list views."""

    assignee = UserPublicSerializer(read_only=True)
    reporter = UserPublicSerializer(read_only=True)
    labels = TaskLabelSerializer(many=True, read_only=True)
    comment_count = serializers.SerializerMethodField()
    attachment_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id", "project", "sprint", "title", "status", "priority",
            "assignee", "reporter", "due_date", "estimated_hours",
            "labels", "position", "comment_count", "attachment_count",
            "created_at", "updated_at", "completed_at",
        ]
        read_only_fields = fields

    def get_comment_count(self, obj):
        # comments app lands in Phase 7; guard so this serializer keeps
        # working before that related_name exists.
        return obj.comments.count() if hasattr(obj, "comments") else 0

    def get_attachment_count(self, obj):
        return obj.attachments.count() if hasattr(obj, "attachments") else 0


class TaskDetailSerializer(TaskListSerializer):
    """Full representation for the task detail modal — same fields plus description."""

    class Meta(TaskListSerializer.Meta):
        fields = TaskListSerializer.Meta.fields + ["description"]
        read_only_fields = fields


class TaskCreateSerializer(serializers.ModelSerializer):
    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee", queryset=User.objects.all(), required=False, allow_null=True
    )
    label_ids = serializers.PrimaryKeyRelatedField(
        source="labels", queryset=TaskLabel.objects.all(), many=True, required=False
    )

    class Meta:
        model = Task
        fields = [
            "id", "project", "sprint", "title", "description", "status", "priority",
            "assignee_id", "due_date", "estimated_hours", "label_ids",
        ]
        read_only_fields = ["id"]

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be empty.")
        return value

    def create(self, validated_data):
        labels = validated_data.pop("labels", [])
        task = Task.objects.create(**validated_data)
        if labels:
            task.labels.set(labels)
        return task


class TaskUpdateSerializer(serializers.ModelSerializer):
    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee", queryset=User.objects.all(), required=False, allow_null=True
    )
    label_ids = serializers.PrimaryKeyRelatedField(
        source="labels", queryset=TaskLabel.objects.all(), many=True, required=False
    )

    class Meta:
        model = Task
        fields = [
            "title", "description", "status", "priority", "sprint",
            "assignee_id", "due_date", "estimated_hours", "label_ids",
        ]

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be empty.")
        return value


class TaskReorderSerializer(serializers.Serializer):
    """
    Body for a drag-and-drop move:
      {"status": "IN_PROGRESS", "position": 2}
    `position` is the new zero-based index within that status column;
    the view re-numbers every task in the column so ordering stays dense.
    """

    status = serializers.ChoiceField(choices=Task.Status.choices)
    position = serializers.IntegerField(min_value=0)


class SprintSerializer(serializers.ModelSerializer):
    task_count = serializers.SerializerMethodField()
    completed_task_count = serializers.SerializerMethodField()

    class Meta:
        model = Sprint
        fields = [
            "id", "project", "name", "goal", "start_date", "end_date",
            "status", "task_count", "completed_task_count", "created_at",
        ]
        read_only_fields = ["id", "project", "created_at"]

    def get_task_count(self, obj):
        return obj.tasks.count()

    def get_completed_task_count(self, obj):
        return obj.tasks.filter(status=Task.Status.DONE).count()

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and start > end:
            raise serializers.ValidationError({"end_date": "End date must be after start date."})
        return attrs


class SprintCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sprint
        fields = ["id", "project", "name", "goal", "start_date", "end_date", "status"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        start = attrs.get("start_date")
        end = attrs.get("end_date")
        if start and end and start > end:
            raise serializers.ValidationError({"end_date": "End date must be after start date."})
        return attrs
