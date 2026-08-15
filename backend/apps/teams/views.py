from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.organizations.models import OrganizationMember
from apps.organizations.permissions import MANAGE_ORG_ROLES, require_membership, require_role
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import Team, TeamMember
from .permissions import require_team_manage_permission
from .serializers import (
    AddTeamMemberSerializer,
    TeamCreateSerializer,
    TeamMemberSerializer,
    TeamSerializer,
)

User = get_user_model()


class TeamListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/teams/?organization={id}  — teams in orgs the user belongs to
    POST /api/teams/                    — owner/admin creates a team
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["organization"]

    def get_queryset(self):
        return (
            Team.objects.filter(organization__members__user=self.request.user)
            .distinct()
            .select_related("organization", "team_leader")
        )

    def get_serializer_class(self):
        return TeamCreateSerializer if self.request.method == "POST" else TeamSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        organization = serializer.validated_data["organization"]
        require_role(request.user, organization, MANAGE_ORG_ROLES)

        team = serializer.save()
        TeamMember.objects.create(team=team, user=request.user)

        output = TeamSerializer(team)
        return Response(output.data, status=status.HTTP_201_CREATED)


class TeamDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/teams/{id}/  — any org member can view
    PATCH  /api/teams/{id}/  — team leader or org owner/admin (assign leader here too)
    DELETE /api/teams/{id}/  — team leader or org owner/admin
    """

    queryset = Team.objects.all()
    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = "id"

    def get_object(self):
        team = super().get_object()
        require_membership(self.request.user, team.organization)
        return team

    def perform_update(self, serializer):
        team = self.get_object()
        require_team_manage_permission(self.request.user, team)
        serializer.save()

    def perform_destroy(self, instance):
        require_team_manage_permission(self.request.user, instance)
        instance.delete()


class TeamMemberListCreateView(APIView):
    """
    GET  /api/teams/{team_id}/members/  — any org member can list
    POST /api/teams/{team_id}/members/  — team leader or org owner/admin adds by email
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        team = get_object_or_404(Team, id=team_id)
        require_membership(request.user, team.organization)
        members = TeamMember.objects.filter(team=team).select_related("user")
        return Response(TeamMemberSerializer(members, many=True).data)

    def post(self, request, team_id):
        team = get_object_or_404(Team, id=team_id)
        require_team_manage_permission(request.user, team)

        serializer = AddTeamMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.get(email=serializer.validated_data["email"])

        if not OrganizationMember.objects.filter(organization=team.organization, user=user).exists():
            raise ValidationError(
                {"email": "This user must be a member of the organization before joining a team."}
            )

        if TeamMember.objects.filter(team=team, user=user).exists():
            raise ValidationError({"email": "This user is already on the team."})

        membership = TeamMember.objects.create(team=team, user=user)
        notify(
            recipient=user,
            actor=request.user,
            type=Notification.Type.TEAM_MEMBER_ADDED,
            title="Added to a team",
            message=f'{request.user.name} added you to "{team.name}"',
            organization=team.organization,
        )
        return Response(TeamMemberSerializer(membership).data, status=status.HTTP_201_CREATED)


class TeamMemberDetailView(APIView):
    """DELETE /api/teams/{team_id}/members/{member_id}/ — leader/admin removes, or member leaves."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, team_id, member_id):
        team = get_object_or_404(Team, id=team_id)
        membership = get_object_or_404(TeamMember, id=member_id, team=team)

        if membership.user_id != request.user.id:
            require_team_manage_permission(request.user, team)

        membership.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
