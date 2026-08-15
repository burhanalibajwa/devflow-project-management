from django.contrib import admin

from .models import Attachment


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ["original_filename", "task", "uploaded_by", "file_size", "created_at"]
    search_fields = ["original_filename", "task__title"]
    readonly_fields = ["id", "file_size", "content_type", "created_at"]
