from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.teams.models import Team

from .models import Project, ProjectMember

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class ProjectTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("powner@example.com", "powner")
        self.pm = make_user("ppm@example.com", "ppm")
        self.member = make_user("pmember@example.com", "pmember")
        self.viewer = make_user("pviewer@example.com", "pviewer")
        self.outsider = make_user("poutsider@example.com", "poutsider")

        self.org = Organization.objects.create(name="ProjOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(
            organization=self.org, user=self.pm, role=OrganizationMember.Role.PROJECT_MANAGER
        )
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)
        OrganizationMember.objects.create(organization=self.org, user=self.viewer, role=OrganizationMember.Role.VIEWER)

        self.team = Team.objects.create(organization=self.org, name="Core Team")


class ProjectCreateTests(ProjectTestBase):
    def test_project_manager_role_can_create_project(self):
        self.client.force_authenticate(self.pm)
        response = self.client.post(
            reverse("projects:list-create"),
            {"organization": str(self.org.id), "name": "E-Commerce Platform", "status": "PLANNING"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Project.objects.filter(name="E-Commerce Platform").exists())

    def test_regular_member_cannot_create_project(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("projects:list-create"),
            {"organization": str(self.org.id), "name": "Mobile App"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_viewer_cannot_create_project(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            reverse("projects:list-create"),
            {"organization": str(self.org.id), "name": "Company Website"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_team_must_belong_to_same_organization(self):
        other_org = Organization.objects.create(name="OtherOrg", owner=self.owner)
        other_team = Team.objects.create(organization=other_org, name="Other Team")

        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("projects:list-create"),
            {"organization": str(self.org.id), "team": str(other_team.id), "name": "Bad Project"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_project_gets_unique_slug_within_org(self):
        self.client.force_authenticate(self.owner)
        self.client.post(reverse("projects:list-create"), {"organization": str(self.org.id), "name": "Website"})
        self.client.post(reverse("projects:list-create"), {"organization": str(self.org.id), "name": "Website"})

        projects = Project.objects.filter(organization=self.org, name="Website")
        self.assertEqual(projects.count(), 2)
        slugs = set(projects.values_list("slug", flat=True))
        self.assertEqual(len(slugs), 2)


class ProjectFilterTests(ProjectTestBase):
    def setUp(self):
        super().setUp()
        Project.objects.create(organization=self.org, name="Active High", status="ACTIVE", priority="HIGH")
        Project.objects.create(organization=self.org, name="Planning Low", status="PLANNING", priority="LOW")

    def test_filter_by_status(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("projects:list-create"), {"status": "ACTIVE"})
        names = [p["name"] for p in response.data["results"]] if "results" in response.data else [
            p["name"] for p in response.data
        ]
        self.assertIn("Active High", names)
        self.assertNotIn("Planning Low", names)

    def test_search_by_name(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("projects:list-create"), {"search": "Planning"})
        data = response.data["results"] if "results" in response.data else response.data
        names = [p["name"] for p in data]
        self.assertIn("Planning Low", names)


class ProjectManageTests(ProjectTestBase):
    def setUp(self):
        super().setUp()
        self.project = Project.objects.create(organization=self.org, name="Managed Project", project_manager=self.pm)
        ProjectMember.objects.create(project=self.project, user=self.owner)

    def test_assigned_manager_can_update_project(self):
        self.client.force_authenticate(self.pm)
        response = self.client.patch(reverse("projects:detail", args=[self.project.id]), {"status": "ACTIVE"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "ACTIVE")

    def test_unrelated_member_cannot_update_project(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("projects:detail", args=[self.project.id]), {"status": "ACTIVE"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_add_member_requires_org_membership(self):
        self.client.force_authenticate(self.pm)
        response = self.client.post(
            reverse("projects:member-list-create", args=[self.project.id]),
            {"email": "poutsider@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_org_member_to_project_succeeds(self):
        self.client.force_authenticate(self.pm)
        response = self.client.post(
            reverse("projects:member-list-create", args=[self.project.id]),
            {"email": "pmember@example.com"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ProjectMember.objects.filter(project=self.project, user=self.member).exists())

    def test_member_can_leave_project(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        self.client.force_authenticate(self.member)
        membership = ProjectMember.objects.get(project=self.project, user=self.member)
        response = self.client.delete(reverse("projects:member-detail", args=[self.project.id, membership.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
