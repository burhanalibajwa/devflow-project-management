from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Organization, OrganizationMember
from .permissions import MANAGE_ORG_ROLES, require_membership, require_role
from .serializers import (
    AddOrganizationMemberSerializer,
    OrganizationCreateSerializer,
    OrganizationMemberSerializer,
    OrganizationSerializer,
    UpdateMemberRoleSerializer,
)

User = get_user_model()


class OrganizationListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/organizations/  — organizations the current user belongs to
    POST /api/organizations/  — create a new org; creator becomes OWNER
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return (
            Organization.objects.filter(members__user=self.request.user)
            .distinct()
            .select_related("owner")
        )

    def get_serializer_class(self):
        return OrganizationCreateSerializer if self.request.method == "POST" else OrganizationSerializer

    def get_serializer_context(self):
        return {"request": self.request}

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        organization = serializer.save(owner=request.user)
        OrganizationMember.objects.create(
            organization=organization, user=request.user, role=OrganizationMember.Role.OWNER
        )
        output = OrganizationSerializer(organization, context={"request": request})
        return Response(output.data, status=status.HTTP_201_CREATED)


class OrganizationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/organizations/{id}/  — any member can view
    PATCH  /api/organizations/{id}/  — owner/admin only
    DELETE /api/organizations/{id}/  — owner only
    """

    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = "id"

    def get_serializer_context(self):
        return {"request": self.request}

    def get_object(self):
        organization = super().get_object()
        require_membership(self.request.user, organization)
        return organization

    def perform_update(self, serializer):
        organization = self.get_object()
        require_role(self.request.user, organization, MANAGE_ORG_ROLES)
        serializer.save()

    def perform_destroy(self, instance):
        require_role(self.request.user, instance, {OrganizationMember.Role.OWNER})
        instance.delete()


class OrganizationMemberListCreateView(APIView):
    """
    GET  /api/organizations/{org_id}/members/  — any member can list
    POST /api/organizations/{org_id}/members/  — owner/admin invites by email
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, org_id):
        organization = get_object_or_404(Organization, id=org_id)
        require_membership(request.user, organization)
        members = OrganizationMember.objects.filter(organization=organization).select_related("user")
        return Response(OrganizationMemberSerializer(members, many=True).data)

    def post(self, request, org_id):
        organization = get_object_or_404(Organization, id=org_id)
        require_role(request.user, organization, MANAGE_ORG_ROLES)

        serializer = AddOrganizationMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.get(email=serializer.validated_data["email"])

        if OrganizationMember.objects.filter(organization=organization, user=user).exists():
            raise ValidationError({"email": "This user is already a member."})

        membership = OrganizationMember.objects.create(
            organization=organization, user=user, role=serializer.validated_data["role"]
        )
        return Response(OrganizationMemberSerializer(membership).data, status=status.HTTP_201_CREATED)


class OrganizationMemberDetailView(APIView):
    """
    PATCH  /api/organizations/{org_id}/members/{member_id}/  — change role (owner/admin only)
    DELETE /api/organizations/{org_id}/members/{member_id}/  — remove member, or leave (self)
    """

    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, org_id, member_id):
        organization = get_object_or_404(Organization, id=org_id)
        require_role(request.user, organization, MANAGE_ORG_ROLES)
        membership = get_object_or_404(OrganizationMember, id=member_id, organization=organization)

        if membership.user_id == organization.owner_id:
            raise PermissionDenied("The organization owner's role cannot be changed.")

        serializer = UpdateMemberRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        membership.role = serializer.validated_data["role"]
        membership.save(update_fields=["role"])
        return Response(OrganizationMemberSerializer(membership).data)

    def delete(self, request, org_id, member_id):
        organization = get_object_or_404(Organization, id=org_id)
        membership = get_object_or_404(OrganizationMember, id=member_id, organization=organization)

        # Members may remove themselves (leave); removing someone else
        # requires owner/admin.
        if membership.user_id != request.user.id:
            require_role(request.user, organization, MANAGE_ORG_ROLES)

        if membership.user_id == organization.owner_id:
            raise PermissionDenied(
                "The organization owner cannot be removed. Delete the organization instead."
            )

        membership.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
