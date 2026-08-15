from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import UserPublicSerializer
from apps.organizations.models import Organization
from apps.projects.models import Project
from apps.projects.serializers import ProjectSerializer
from apps.tasks.models import Task
from apps.tasks.serializers import TaskListSerializer
from apps.teams.models import Team
from apps.teams.serializers import TeamSerializer

User = get_user_model()

MAX_RESULTS_PER_CATEGORY = 8


class GlobalSearchView(APIView):
    """
    GET /api/search/?q=&organization=

    Searches projects, tasks, teams, and users — every result is scoped to
    organizations the requesting user actually belongs to, so search can
    never be used to enumerate data outside your own workspaces.
    `organization` narrows to a single org; omitted, it searches all orgs
    the user is in.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        organization_id = request.query_params.get("organization")

        if not query:
            return Response({"projects": [], "tasks": [], "teams": [], "users": []})

        user_orgs = Organization.objects.filter(members__user=request.user).distinct()
        if organization_id:
            user_orgs = user_orgs.filter(id=organization_id)

        projects = (
            Project.objects.filter(organization__in=user_orgs)
            .filter(Q(name__icontains=query) | Q(description__icontains=query))
            .select_related("organization", "team", "project_manager")
            .distinct()[:MAX_RESULTS_PER_CATEGORY]
        )

        tasks = (
            Task.objects.filter(project__organization__in=user_orgs)
            .filter(Q(title__icontains=query) | Q(description__icontains=query))
            .select_related("project", "assignee", "reporter")
            .prefetch_related("labels")
            .distinct()[:MAX_RESULTS_PER_CATEGORY]
        )

        teams = (
            Team.objects.filter(organization__in=user_orgs)
            .filter(Q(name__icontains=query) | Q(description__icontains=query))
            .select_related("organization", "team_leader")
            .distinct()[:MAX_RESULTS_PER_CATEGORY]
        )

        users = (
            User.objects.filter(organization_memberships__organization__in=user_orgs)
            .filter(Q(name__icontains=query) | Q(username__icontains=query) | Q(email__icontains=query))
            .distinct()[:MAX_RESULTS_PER_CATEGORY]
        )

        return Response(
            {
                "projects": ProjectSerializer(projects, many=True).data,
                "tasks": TaskListSerializer(tasks, many=True).data,
                "teams": TeamSerializer(teams, many=True).data,
                "users": UserPublicSerializer(users, many=True).data,
            }
        )
