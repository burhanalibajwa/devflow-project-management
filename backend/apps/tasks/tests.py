from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project

from .models import Task, TaskLabel

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class TaskTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("towner2@example.com", "towner2")
        self.member = make_user("tmember2@example.com", "tmember2")
        self.viewer = make_user("tviewer2@example.com", "tviewer2")
        self.outsider = make_user("toutsider2@example.com", "toutsider2")

        self.org = Organization.objects.create(name="TaskOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)
        OrganizationMember.objects.create(organization=self.org, user=self.viewer, role=OrganizationMember.Role.VIEWER)

        self.project = Project.objects.create(organization=self.org, name="Task Project")


class TaskCreateTests(TaskTestBase):
    def test_member_can_create_task(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("tasks:list-create"),
            {"project": str(self.project.id), "title": "Build login form"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        task = Task.objects.get(title="Build login form")
        self.assertEqual(task.reporter, self.member)
        self.assertEqual(task.status, Task.Status.TODO)

    def test_viewer_cannot_create_task(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            reverse("tasks:list-create"),
            {"project": str(self.project.id), "title": "Should fail"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_outsider_cannot_create_task(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(
            reverse("tasks:list-create"),
            {"project": str(self.project.id), "title": "Should fail"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_new_tasks_stack_at_end_of_column(self):
        self.client.force_authenticate(self.member)
        self.client.post(reverse("tasks:list-create"), {"project": str(self.project.id), "title": "First"})
        self.client.post(reverse("tasks:list-create"), {"project": str(self.project.id), "title": "Second"})

        first = Task.objects.get(title="First")
        second = Task.objects.get(title="Second")
        self.assertEqual(first.position, 0)
        self.assertEqual(second.position, 1)


class TaskUpdateDeleteTests(TaskTestBase):
    def setUp(self):
        super().setUp()
        self.task = Task.objects.create(project=self.project, title="Existing task", reporter=self.owner)

    def test_member_can_update_task(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("tasks:detail", args=[self.task.id]), {"priority": "HIGH"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(self.task.priority, "HIGH")

    def test_viewer_cannot_update_task(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.patch(reverse("tasks:detail", args=[self.task.id]), {"priority": "HIGH"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_setting_status_done_sets_completed_at(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("tasks:detail", args=[self.task.id]), {"status": "DONE"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertIsNotNone(self.task.completed_at)

    def test_moving_off_done_clears_completed_at(self):
        self.task.status = Task.Status.DONE
        self.task.save()
        self.assertIsNotNone(self.task.completed_at)

        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("tasks:detail", args=[self.task.id]), {"status": "IN_PROGRESS"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertIsNone(self.task.completed_at)

    def test_member_cannot_delete_task_but_owner_can(self):
        self.client.force_authenticate(self.member)
        response = self.client.delete(reverse("tasks:detail", args=[self.task.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.owner)
        response = self.client.delete(reverse("tasks:detail", args=[self.task.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class TaskFilterTests(TaskTestBase):
    def setUp(self):
        super().setUp()
        Task.objects.create(project=self.project, title="High priority bug", priority="HIGH", status="TODO")
        Task.objects.create(project=self.project, title="Low priority chore", priority="LOW", status="DONE")

    def test_filter_by_status(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("tasks:list-create"), {"status": "DONE"})
        titles = [t["title"] for t in response.data["results"]] if "results" in response.data else [
            t["title"] for t in response.data
        ]
        self.assertIn("Low priority chore", titles)
        self.assertNotIn("High priority bug", titles)

    def test_search_by_title(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("tasks:list-create"), {"search": "bug"})
        data = response.data["results"] if "results" in response.data else response.data
        titles = [t["title"] for t in data]
        self.assertIn("High priority bug", titles)


class TaskReorderTests(TaskTestBase):
    def setUp(self):
        super().setUp()
        self.t1 = Task.objects.create(project=self.project, title="A", status="TODO", position=0)
        self.t2 = Task.objects.create(project=self.project, title="B", status="TODO", position=1)
        self.t3 = Task.objects.create(project=self.project, title="C", status="TODO", position=2)

    def test_reorder_within_same_column(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("tasks:reorder", args=[self.t3.id]), {"status": "TODO", "position": 0}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.t1.refresh_from_db()
        self.t2.refresh_from_db()
        self.t3.refresh_from_db()
        self.assertEqual(self.t3.position, 0)
        self.assertEqual(self.t1.position, 1)
        self.assertEqual(self.t2.position, 2)

    def test_move_between_columns_updates_status_and_positions(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("tasks:reorder", args=[self.t1.id]), {"status": "IN_PROGRESS", "position": 0}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.t1.refresh_from_db()
        self.t2.refresh_from_db()
        self.t3.refresh_from_db()

        self.assertEqual(self.t1.status, "IN_PROGRESS")
        self.assertEqual(self.t1.position, 0)
        # TODO column should have been renumbered densely after t1 left.
        self.assertEqual(self.t2.position, 0)
        self.assertEqual(self.t3.position, 1)

    def test_viewer_cannot_reorder(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            reverse("tasks:reorder", args=[self.t1.id]), {"status": "TODO", "position": 0}
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class TaskLabelTests(TaskTestBase):
    def test_member_can_create_label(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("tasks:label-list-create"),
            {"organization": str(self.org.id), "name": "bug", "color": "#ef4444"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_viewer_cannot_create_label(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            reverse("tasks:label-list-create"),
            {"organization": str(self.org.id), "name": "bug"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_task_with_labels(self):
        label = TaskLabel.objects.create(organization=self.org, name="backend", color="#3d6bfa")
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("tasks:list-create"),
            {
                "project": str(self.project.id),
                "title": "Task with label",
                "label_ids": [str(label.id)],
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        task = Task.objects.get(title="Task with label")
        self.assertIn(label, task.labels.all())


class SprintTests(TaskTestBase):
    def test_owner_can_create_sprint(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("tasks:sprint-list-create"),
            {
                "project": str(self.project.id),
                "name": "Sprint 1",
                "start_date": "2026-01-01",
                "end_date": "2026-01-14",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_member_cannot_create_sprint(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("tasks:sprint-list-create"),
            {"project": str(self.project.id), "name": "Sprint 2"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_sprint_rejects_end_before_start(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("tasks:sprint-list-create"),
            {
                "project": str(self.project.id),
                "name": "Bad sprint",
                "start_date": "2026-02-01",
                "end_date": "2026-01-01",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_task_can_be_assigned_to_sprint(self):
        from .models import Sprint

        sprint = Sprint.objects.create(project=self.project, name="Sprint A")
        task = Task.objects.create(project=self.project, title="Sprint task", reporter=self.owner)

        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("tasks:detail", args=[task.id]), {"sprint": str(sprint.id)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertEqual(task.sprint_id, sprint.id)

    def test_sprint_task_counts(self):
        from .models import Sprint

        sprint = Sprint.objects.create(project=self.project, name="Sprint B")
        Task.objects.create(project=self.project, title="T1", sprint=sprint, status="DONE")
        Task.objects.create(project=self.project, title="T2", sprint=sprint, status="TODO")

        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("tasks:sprint-detail", args=[sprint.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["task_count"], 2)
        self.assertEqual(response.data["completed_task_count"], 1)
