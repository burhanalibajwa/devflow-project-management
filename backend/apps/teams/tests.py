from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember

from .models import Team, TeamMember

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class TeamTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("towner@example.com", "towner")
        self.admin = make_user("tadmin@example.com", "tadmin")
        self.member = make_user("tmember@example.com", "tmember")
        self.outsider = make_user("toutsider@example.com", "toutsider")

        self.org = Organization.objects.create(name="TeamOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.admin, role=OrganizationMember.Role.ADMIN)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)


class TeamCreateTests(TeamTestBase):
    def test_admin_can_create_team(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("teams:list-create"),
            {"organization": str(self.org.id), "name": "Development", "description": "Dev team"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Team.objects.filter(name="Development", organization=self.org).exists())

    def test_member_cannot_create_team(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("teams:list-create"),
            {"organization": str(self.org.id), "name": "QA"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_outsider_cannot_create_team(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(
            reverse("teams:list-create"),
            {"organization": str(self.org.id), "name": "Marketing"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class TeamManagementTests(TeamTestBase):
    def setUp(self):
        super().setUp()
        self.team = Team.objects.create(organization=self.org, name="Design")
        TeamMember.objects.create(team=self.team, user=self.owner)

    def test_assign_team_leader(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            reverse("teams:detail", args=[self.team.id]), {"team_leader_id": str(self.member.id)}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.team.refresh_from_db()
        self.assertEqual(self.team.team_leader_id, self.member.id)

    def test_team_leader_can_manage_team(self):
        self.team.team_leader = self.member
        self.team.save(update_fields=["team_leader"])

        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("teams:detail", args=[self.team.id]), {"description": "Updated"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_regular_member_without_leadership_cannot_manage(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("teams:detail", args=[self.team.id]), {"description": "Hack"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_add_team_member_requires_org_membership_first(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("teams:member-list-create", args=[self.team.id]),
            {"email": "toutsider@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_org_member_to_team_succeeds(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("teams:member-list-create", args=[self.team.id]),
            {"email": "tmember@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(TeamMember.objects.filter(team=self.team, user=self.member).exists())

    def test_member_can_leave_team(self):
        TeamMember.objects.create(team=self.team, user=self.member)
        self.client.force_authenticate(self.member)
        membership = TeamMember.objects.get(team=self.team, user=self.member)
        response = self.client.delete(reverse("teams:member-detail", args=[self.team.id, membership.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
