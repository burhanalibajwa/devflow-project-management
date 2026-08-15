from django.db.models import Count
from django.utils import timezone
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.activity.models import ActivityLog
from apps.activity.serializers import ActivityLogSerializer
from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer
from apps.projects.models import Project
from apps.tasks.models import Task


def _user_projects_qs(user, organization_id=None, project_id=None):
    qs = Project.objects.filter(organization__members__user=user).distinct()
    if organization_id:
        qs = qs.filter(organization_id=organization_id)
    if project_id:
        qs = qs.filter(id=project_id)
    return qs


class DashboardStatsView(APIView):
    """
    GET /api/dashboard/?organization=&project=

    Returns everything the main dashboard page needs in one call: summary
    counts, tasks-by-status/priority (for pie/bar charts), per-project
    progress, a productivity leaderboard, and recent activity/notifications.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        organization_id = request.query_params.get("organization")
        project_id = request.query_params.get("project")

        projects = _user_projects_qs(request.user, organization_id, project_id)
        tasks = Task.objects.filter(project__in=projects)

        today = timezone.now().date()

        total_tasks = tasks.count()
        completed_tasks = tasks.filter(status=Task.Status.DONE).count()

        tasks_by_status = dict(
            tasks.values("status").annotate(count=Count("id")).values_list("status", "count")
        )
        tasks_by_priority = dict(
            tasks.values("priority").annotate(count=Count("id")).values_list("priority", "count")
        )

        project_progress = []
        for project in projects:
            project_tasks = tasks.filter(project=project)
            p_total = project_tasks.count()
            p_done = project_tasks.filter(status=Task.Status.DONE).count()
            project_progress.append(
                {
                    "project_id": str(project.id),
                    "project_name": project.name,
                    "total_tasks": p_total,
                    "completed_tasks": p_done,
                    "progress_percent": round((p_done / p_total) * 100, 1) if p_total else 0,
                }
            )

        team_productivity = list(
            tasks.filter(status=Task.Status.DONE, assignee__isnull=False)
            .values("assignee__id", "assignee__name")
            .annotate(completed_count=Count("id"))
            .order_by("-completed_count")[:10]
        )

        recent_activity_qs = ActivityLog.objects.filter(organization__members__user=request.user)
        if organization_id:
            recent_activity_qs = recent_activity_qs.filter(organization_id=organization_id)
        if project_id:
            recent_activity_qs = recent_activity_qs.filter(project_id=project_id)
        recent_activity = recent_activity_qs.select_related("actor")[:10]

        recent_notifications = Notification.objects.filter(recipient=request.user)[:10]

        return Response(
            {
                "total_projects": projects.count(),
                "active_projects": projects.filter(status=Project.Status.ACTIVE).count(),
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "pending_tasks": total_tasks - completed_tasks,
                "overdue_tasks": tasks.filter(due_date__lt=today).exclude(status=Task.Status.DONE).count(),
                "assigned_to_me": tasks.filter(assignee=request.user).count(),
                "tasks_by_status": tasks_by_status,
                "tasks_by_priority": tasks_by_priority,
                "project_progress": project_progress,
                "team_productivity": team_productivity,
                "recent_activity": ActivityLogSerializer(recent_activity, many=True).data,
                "recent_notifications": NotificationSerializer(recent_notifications, many=True).data,
            }
        )
