from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.activity.services import log_activity
from apps.organizations.models import OrganizationMember
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.organizations.permissions import require_membership

from .models import Project, ProjectMember
from .permissions import require_can_create_project, require_can_manage_project
from .serializers import (
    AddProjectMemberSerializer,
    ProjectCreateSerializer,
    ProjectMemberSerializer,
    ProjectSerializer,
)

User = get_user_model()


class ProjectListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/projects/?organization=&team=&status=&priority=&search=&ordering=
    POST /api/projects/  — owner/admin/project-manager role creates a project
    """

    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["organization", "team", "status", "priority"]
    search_fields = ["name", "description"]
    ordering_fields = ["created_at", "deadline", "priority", "name"]

    def get_queryset(self):
        return (
            Project.objects.filter(organization__members__user=self.request.user)
            .distinct()
            .select_related("organization", "team", "project_manager")
        )

    def get_serializer_class(self):
        return ProjectCreateSerializer if self.request.method == "POST" else ProjectSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        organization = serializer.validated_data["organization"]
        require_can_create_project(request.user, organization)

        project = serializer.save()
        ProjectMember.objects.create(project=project, user=request.user)

        log_activity(
            organization=organization,
            actor=request.user,
            verb="created_project",
            description=f'{request.user.name} created project "{project.name}"',
            project=project,
        )

        output = ProjectSerializer(project)
        return Response(output.data, status=status.HTTP_201_CREATED)


class ProjectDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/projects/{id}/  — any org member can view
    PATCH  /api/projects/{id}/  — project manager or org owner/admin
    DELETE /api/projects/{id}/  — project manager or org owner/admin
    """

    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "id"

    def get_object(self):
        project = super().get_object()
        require_membership(self.request.user, project.organization)
        return project

    def perform_update(self, serializer):
        project = self.get_object()
        require_can_manage_project(self.request.user, project)
        serializer.save()

    def perform_destroy(self, instance):
        require_can_manage_project(self.request.user, instance)
        instance.delete()


class ProjectMemberListCreateView(APIView):
    """
    GET  /api/projects/{project_id}/members/  — any org member can list
    POST /api/projects/{project_id}/members/  — project manager/org admin adds by email
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, project_id):
        project = get_object_or_404(Project, id=project_id)
        require_membership(request.user, project.organization)
        members = ProjectMember.objects.filter(project=project).select_related("user")
        return Response(ProjectMemberSerializer(members, many=True).data)

    def post(self, request, project_id):
        project = get_object_or_404(Project, id=project_id)
        require_can_manage_project(request.user, project)

        serializer = AddProjectMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.get(email=serializer.validated_data["email"])

        if not OrganizationMember.objects.filter(organization=project.organization, user=user).exists():
            raise ValidationError(
                {"email": "This user must be a member of the organization before joining a project."}
            )

        if ProjectMember.objects.filter(project=project, user=user).exists():
            raise ValidationError({"email": "This user is already on the project."})

        membership = ProjectMember.objects.create(project=project, user=user)
        notify(
            recipient=user,
            actor=request.user,
            type=Notification.Type.PROJECT_MEMBER_ADDED,
            title="Added to a project",
            message=f'{request.user.name} added you to "{project.name}"',
            organization=project.organization,
            project=project,
        )
        return Response(ProjectMemberSerializer(membership).data, status=status.HTTP_201_CREATED)


class ProjectMemberDetailView(APIView):
    """DELETE /api/projects/{project_id}/members/{member_id}/ — manager/admin removes, or member leaves."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, project_id, member_id):
        project = get_object_or_404(Project, id=project_id)
        membership = get_object_or_404(ProjectMember, id=member_id, project=project)

        if membership.user_id != request.user.id:
            require_can_manage_project(request.user, project)

        membership.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
