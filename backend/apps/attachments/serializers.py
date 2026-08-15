from django.conf import settings
from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer

from .models import Attachment, validate_attachment_extension


class AttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = UserPublicSerializer(read_only=True)

    class Meta:
        model = Attachment
        fields = [
            "id", "task", "file", "original_filename", "file_size",
            "content_type", "uploaded_by", "created_at",
        ]
        read_only_fields = [
            "id", "task", "original_filename", "file_size",
            "content_type", "uploaded_by", "created_at",
        ]

    def validate_file(self, value):
        validate_attachment_extension(value.name)
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if value.size > max_bytes:
            raise serializers.ValidationError(
                f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB limit."
            )
        return value

    def create(self, validated_data):
        file_obj = validated_data["file"]
        validated_data["original_filename"] = file_obj.name
        validated_data["file_size"] = file_obj.size
        validated_data["content_type"] = getattr(file_obj, "content_type", "") or ""
        return super().create(validated_data)
