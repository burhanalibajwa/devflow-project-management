from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class DashboardTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("downer@example.com", "downer")
        self.member = make_user("dmember@example.com", "dmember")
        self.org = Organization.objects.create(name="DashOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)

        self.project = Project.objects.create(organization=self.org, name="Dash Project", status="ACTIVE")
        Task.objects.create(project=self.project, title="Done task", status="DONE", priority="HIGH", assignee=self.member)
        Task.objects.create(project=self.project, title="Todo task", status="TODO", priority="LOW", assignee=self.owner)
        Task.objects.create(project=self.project, title="In progress task", status="IN_PROGRESS", priority="MEDIUM")


class DashboardStatsTests(DashboardTestBase):
    def test_dashboard_returns_correct_counts(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("dashboard:stats"), {"organization": str(self.org.id)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertEqual(response.data["total_tasks"], 3)
        self.assertEqual(response.data["completed_tasks"], 1)
        self.assertEqual(response.data["pending_tasks"], 2)
        self.assertEqual(response.data["total_projects"], 1)
        self.assertEqual(response.data["active_projects"], 1)

    def test_dashboard_tasks_by_status_breakdown(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("dashboard:stats"), {"organization": str(self.org.id)})
        self.assertEqual(response.data["tasks_by_status"].get("DONE"), 1)
        self.assertEqual(response.data["tasks_by_status"].get("TODO"), 1)

    def test_dashboard_project_progress(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("dashboard:stats"), {"organization": str(self.org.id)})
        progress = response.data["project_progress"][0]
        self.assertEqual(progress["total_tasks"], 3)
        self.assertEqual(progress["completed_tasks"], 1)

    def test_dashboard_scoped_to_membership(self):
        outsider = make_user("doutsider@example.com", "doutsider")
        self.client.force_authenticate(outsider)
        response = self.client.get(reverse("dashboard:stats"))
        self.assertEqual(response.data["total_tasks"], 0)


class ReportTests(DashboardTestBase):
    def test_task_completion_report(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("reports:task-completion"), {"project": str(self.project.id)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["total_tasks"], 3)
        self.assertEqual(response.data["completed_tasks"], 1)

    def test_project_progress_report(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("reports:project-progress"), {"organization": str(self.org.id)})
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["project_name"], "Dash Project")

    def test_team_productivity_report(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("reports:team-productivity"))
        names = [entry["assignee__name"] for entry in response.data]
        self.assertIn("Dmember", names)

    def test_overdue_tasks_report(self):
        from datetime import timedelta

        from django.utils import timezone

        overdue_task = Task.objects.create(
            project=self.project,
            title="Overdue task",
            status="TODO",
            due_date=timezone.now().date() - timedelta(days=2),
        )
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("reports:overdue-tasks"))
        titles = [t["title"] for t in response.data]
        self.assertIn("Overdue task", titles)

    def test_priority_distribution_report(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("reports:priority-distribution"), {"project": str(self.project.id)})
        self.assertEqual(response.data.get("HIGH"), 1)

    def test_status_distribution_report(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("reports:status-distribution"), {"project": str(self.project.id)})
        self.assertEqual(response.data.get("DONE"), 1)

    def test_reports_scoped_to_membership(self):
        outsider = make_user("routsider@example.com", "routsider")
        self.client.force_authenticate(outsider)
        response = self.client.get(reverse("reports:task-completion"))
        self.assertEqual(response.data["total_tasks"], 0)


class GlobalSearchTests(DashboardTestBase):
    def test_search_finds_project_and_task(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("search:global"), {"q": "Dash"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        project_names = [p["name"] for p in response.data["projects"]]
        self.assertIn("Dash Project", project_names)

    def test_search_finds_task_by_title(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("search:global"), {"q": "Todo task"})
        task_titles = [t["title"] for t in response.data["tasks"]]
        self.assertIn("Todo task", task_titles)

    def test_search_empty_query_returns_empty(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("search:global"), {"q": ""})
        self.assertEqual(response.data["projects"], [])

    def test_search_scoped_to_membership(self):
        outsider = make_user("soutsider@example.com", "soutsider")
        self.client.force_authenticate(outsider)
        response = self.client.get(reverse("search:global"), {"q": "Dash"})
        self.assertEqual(response.data["projects"], [])

    def test_search_finds_user_by_name(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("search:global"), {"q": "Dmember"})
        names = [u["name"] for u in response.data["users"]]
        self.assertIn("Dmember", names)
