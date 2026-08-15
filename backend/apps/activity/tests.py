from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

from .models import ActivityLog

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class ActivityLogTests(APITestCase):
    def setUp(self):
        self.owner = make_user("actowner@example.com", "actowner")
        self.member = make_user("actmember@example.com", "actmember")
        self.outsider = make_user("actoutsider@example.com", "actoutsider")

        self.org = Organization.objects.create(name="ActivityOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)

    def test_creating_project_writes_activity_log(self):
        self.client.force_authenticate(self.owner)
        self.client.post(reverse("projects:list-create"), {"organization": str(self.org.id), "name": "Logged Project"})

        self.assertTrue(
            ActivityLog.objects.filter(organization=self.org, verb="created_project").exists()
        )

    def test_creating_task_writes_activity_log(self):
        project = Project.objects.create(organization=self.org, name="Task Log Project")
        self.client.force_authenticate(self.member)
        self.client.post(reverse("tasks:list-create"), {"project": str(project.id), "title": "Logged task"})

        self.assertTrue(ActivityLog.objects.filter(verb="created_task", project=project).exists())

    def test_status_change_writes_activity_log(self):
        project = Project.objects.create(organization=self.org, name="Status Log Project")
        task = Task.objects.create(project=project, title="Status task", reporter=self.owner)

        self.client.force_authenticate(self.member)
        self.client.patch(reverse("tasks:detail", args=[task.id]), {"status": "IN_PROGRESS"})

        self.assertTrue(ActivityLog.objects.filter(verb="changed_status", task=task).exists())

    def test_comment_writes_activity_log(self):
        project = Project.objects.create(organization=self.org, name="Comment Log Project")
        task = Task.objects.create(project=project, title="Comment task", reporter=self.owner)

        self.client.force_authenticate(self.member)
        self.client.post(reverse("comments:list-create", args=[task.id]), {"content": "Nice work"})

        self.assertTrue(ActivityLog.objects.filter(verb="added_comment", task=task).exists())

    def test_activity_list_scoped_to_org_membership(self):
        project = Project.objects.create(organization=self.org, name="Visible Project")
        ActivityLog.objects.create(
            organization=self.org, project=project, actor=self.owner, verb="created_project", description="test"
        )

        self.client.force_authenticate(self.member)
        response = self.client.get(reverse("activity:list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(self.outsider)
        response = self.client.get(reverse("activity:list"))
        data = response.data["results"] if "results" in response.data else response.data
        self.assertEqual(len(data), 0)
