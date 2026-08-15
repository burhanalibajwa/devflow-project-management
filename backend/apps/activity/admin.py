from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ["description", "actor", "organization", "project", "task", "created_at"]
    list_filter = ["verb", "organization"]
    search_fields = ["description", "actor__email"]
    readonly_fields = ["id", "created_at"]
