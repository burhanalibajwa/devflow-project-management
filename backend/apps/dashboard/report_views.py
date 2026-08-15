from django.db.models import Count
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.projects.models import Project
from apps.tasks.models import Task
from apps.tasks.serializers import TaskListSerializer


def _scoped_tasks(user, params):
    """Every report starts from 'tasks in orgs I belong to', then narrows
    by whichever of project/team/user/date-range was passed."""
    tasks = Task.objects.filter(project__organization__members__user=user).distinct()

    project_id = params.get("project")
    team_id = params.get("team")
    user_id = params.get("user")
    start_date = parse_date(params.get("start_date")) if params.get("start_date") else None
    end_date = parse_date(params.get("end_date")) if params.get("end_date") else None

    if project_id:
        tasks = tasks.filter(project_id=project_id)
    if team_id:
        tasks = tasks.filter(project__team_id=team_id)
    if user_id:
        tasks = tasks.filter(assignee_id=user_id)
    if start_date:
        tasks = tasks.filter(created_at__date__gte=start_date)
    if end_date:
        tasks = tasks.filter(created_at__date__lte=end_date)

    return tasks


class TaskCompletionReportView(APIView):
    """GET /api/reports/task-completion/?project=&team=&user=&start_date=&end_date="""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        tasks = _scoped_tasks(request.user, request.query_params)
        total = tasks.count()
        completed = tasks.filter(status=Task.Status.DONE).count()
        return Response(
            {
                "total_tasks": total,
                "completed_tasks": completed,
                "completion_rate_percent": round((completed / total) * 100, 1) if total else 0,
            }
        )


class ProjectProgressReportView(APIView):
    """GET /api/reports/project-progress/?organization=&team="""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        projects = Project.objects.filter(organization__members__user=request.user).distinct()

        organization_id = request.query_params.get("organization")
        team_id = request.query_params.get("team")
        if organization_id:
            projects = projects.filter(organization_id=organization_id)
        if team_id:
            projects = projects.filter(team_id=team_id)

        data = []
        for project in projects:
            tasks = Task.objects.filter(project=project)
            total = tasks.count()
            done = tasks.filter(status=Task.Status.DONE).count()
            data.append(
                {
                    "project_id": str(project.id),
                    "project_name": project.name,
                    "status": project.status,
                    "total_tasks": total,
                    "completed_tasks": done,
                    "progress_percent": round((done / total) * 100, 1) if total else 0,
                }
            )
        return Response(data)


class TeamProductivityReportView(APIView):
    """GET /api/reports/team-productivity/?organization=&team=&start_date=&end_date="""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        tasks = _scoped_tasks(request.user, request.query_params).filter(
            status=Task.Status.DONE, assignee__isnull=False
        )
        data = list(
            tasks.values("assignee__id", "assignee__name")
            .annotate(completed_count=Count("id"))
            .order_by("-completed_count")
        )
        return Response(data)


class OverdueTasksReportView(APIView):
    """GET /api/reports/overdue-tasks/?project=&team=&user="""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        tasks = (
            _scoped_tasks(request.user, request.query_params)
            .filter(due_date__lt=today)
            .exclude(status=Task.Status.DONE)
            .select_related("assignee", "reporter", "project")
            .prefetch_related("labels")
        )
        return Response(TaskListSerializer(tasks, many=True).data)


class PriorityDistributionReportView(APIView):
    """GET /api/reports/priority-distribution/?project=&team=&user=&start_date=&end_date="""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        tasks = _scoped_tasks(request.user, request.query_params)
        data = dict(tasks.values("priority").annotate(count=Count("id")).values_list("priority", "count"))
        return Response(data)


class StatusDistributionReportView(APIView):
    """GET /api/reports/status-distribution/?project=&team=&user=&start_date=&end_date="""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        tasks = _scoped_tasks(request.user, request.query_params)
        data = dict(tasks.values("status").annotate(count=Count("id")).values_list("status", "count"))
        return Response(data)
