from django.contrib import admin

from .models import Project, ProjectMember


class ProjectMemberInline(admin.TabularInline):
    model = ProjectMember
    extra = 0
    readonly_fields = ["joined_at"]


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "organization", "team", "status", "priority", "deadline", "created_at"]
    list_filter = ["status", "priority", "organization"]
    search_fields = ["name", "slug", "organization__name"]
    readonly_fields = ["id", "slug", "created_at", "updated_at"]
    inlines = [ProjectMemberInline]


@admin.register(ProjectMember)
class ProjectMemberAdmin(admin.ModelAdmin):
    list_display = ["user", "project", "joined_at"]
    search_fields = ["user__email", "project__name"]
    readonly_fields = ["id", "joined_at"]
