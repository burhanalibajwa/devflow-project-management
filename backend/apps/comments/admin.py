from django.contrib import admin

from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["author", "task", "created_at", "updated_at"]
    search_fields = ["content", "author__email", "task__title"]
    readonly_fields = ["id", "created_at", "updated_at"]
