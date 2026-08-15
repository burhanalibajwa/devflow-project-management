from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer

from .models import Comment


class CommentSerializer(serializers.ModelSerializer):
    author = UserPublicSerializer(read_only=True)
    is_edited = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "task", "author", "content", "is_edited", "created_at", "updated_at"]
        read_only_fields = ["id", "task", "author", "is_edited", "created_at", "updated_at"]

    def get_is_edited(self, obj):
        return (obj.updated_at - obj.created_at).total_seconds() > 1


class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ["id", "content"]
        read_only_fields = ["id"]

    def validate_content(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Comment cannot be empty.")
        return value
