from django.contrib import admin

from .models import Sprint, Task, TaskLabel


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "project", "sprint", "status", "priority", "assignee", "due_date", "position"]
    list_filter = ["status", "priority", "project"]
    search_fields = ["title", "description"]
    readonly_fields = ["id", "created_at", "updated_at", "completed_at"]
    filter_horizontal = ["labels"]


@admin.register(TaskLabel)
class TaskLabelAdmin(admin.ModelAdmin):
    list_display = ["name", "organization", "color"]
    list_filter = ["organization"]
    search_fields = ["name"]


@admin.register(Sprint)
class SprintAdmin(admin.ModelAdmin):
    list_display = ["name", "project", "status", "start_date", "end_date"]
    list_filter = ["status", "project"]
    search_fields = ["name", "project__name"]
    readonly_fields = ["id", "created_at"]
