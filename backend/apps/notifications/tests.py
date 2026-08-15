from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

from .models import Notification
from .services import notify

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class NotifyServiceTests(APITestCase):
    def setUp(self):
        self.owner = make_user("nowner@example.com", "nowner")
        self.member = make_user("nmember@example.com", "nmember")
        self.org = Organization.objects.create(name="NotifyOrg", owner=self.owner)

    def test_notify_creates_notification(self):
        notification = notify(
            recipient=self.member,
            actor=self.owner,
            type=Notification.Type.TASK_ASSIGNED,
            title="Test",
            message="Test message",
            organization=self.org,
        )
        self.assertIsNotNone(notification)
        self.assertEqual(notification.recipient, self.member)
        self.assertFalse(notification.is_read)

    def test_notify_skips_self_notification(self):
        notification = notify(
            recipient=self.owner,
            actor=self.owner,
            type=Notification.Type.TASK_ASSIGNED,
            title="Test",
            message="Test",
            organization=self.org,
        )
        self.assertIsNone(notification)
        self.assertEqual(Notification.objects.filter(recipient=self.owner).count(), 0)

    def test_notify_handles_missing_channel_layer_gracefully(self):
        # Even without a running Redis in the test environment, notify()
        # should not raise — it degrades to DB-only.
        notification = notify(
            recipient=self.member,
            actor=None,
            type=Notification.Type.TASK_DEADLINE_APPROACHING,
            title="Deadline",
            message="Due soon",
            organization=self.org,
        )
        self.assertIsNotNone(notification)


class TaskAssignmentNotificationTests(APITestCase):
    def setUp(self):
        self.owner = make_user("towner3@example.com", "towner3")
        self.member = make_user("tmember3@example.com", "tmember3")
        self.org = Organization.objects.create(name="TaskNotifyOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)
        self.project = Project.objects.create(organization=self.org, name="Notify Project")

    def test_assigning_task_on_create_notifies_assignee(self):
        self.client.force_authenticate(self.owner)
        self.client.post(
            reverse("tasks:list-create"),
            {"project": str(self.project.id), "title": "Assigned task", "assignee_id": str(self.member.id)},
        )
        self.assertTrue(
            Notification.objects.filter(recipient=self.member, type=Notification.Type.TASK_ASSIGNED).exists()
        )

    def test_reassigning_task_on_update_notifies_new_assignee(self):
        task = Task.objects.create(project=self.project, title="Reassign me", reporter=self.owner)
        self.client.force_authenticate(self.owner)
        self.client.patch(reverse("tasks:detail", args=[task.id]), {"assignee_id": str(self.member.id)})
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.member, type=Notification.Type.TASK_ASSIGNED, task=task
            ).exists()
        )

    def test_status_change_notifies_assignee(self):
        task = Task.objects.create(project=self.project, title="Status task", reporter=self.owner, assignee=self.member)
        self.client.force_authenticate(self.owner)
        self.client.patch(reverse("tasks:detail", args=[task.id]), {"status": "IN_PROGRESS"})
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.member, type=Notification.Type.TASK_STATUS_CHANGED, task=task
            ).exists()
        )


class CommentMentionNotificationTests(APITestCase):
    def setUp(self):
        self.owner = make_user("cnowner@example.com", "cnowner")
        self.member = make_user("cnmember@example.com", "cnmember")
        self.org = Organization.objects.create(name="MentionOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)
        self.project = Project.objects.create(organization=self.org, name="Mention Project")
        self.task = Task.objects.create(project=self.project, title="Mention task", reporter=self.owner)

    def test_mention_in_comment_notifies_mentioned_user(self):
        self.client.force_authenticate(self.owner)
        self.client.post(
            reverse("comments:list-create", args=[self.task.id]),
            {"content": f"hey @{self.member.username} take a look"},
        )
        self.assertTrue(
            Notification.objects.filter(recipient=self.member, type=Notification.Type.MENTION).exists()
        )

    def test_comment_notifies_assignee_when_not_mentioned(self):
        self.task.assignee = self.member
        self.task.save(update_fields=["assignee"])

        self.client.force_authenticate(self.owner)
        self.client.post(reverse("comments:list-create", args=[self.task.id]), {"content": "no mention here"})

        self.assertTrue(
            Notification.objects.filter(recipient=self.member, type=Notification.Type.TASK_COMMENT).exists()
        )


class NotificationEndpointTests(APITestCase):
    def setUp(self):
        self.owner = make_user("endowner@example.com", "endowner")
        self.org = Organization.objects.create(name="EndpointOrg", owner=self.owner)
        self.n1 = Notification.objects.create(
            recipient=self.owner, type=Notification.Type.TASK_ASSIGNED, title="A", message="a", organization=self.org
        )
        self.n2 = Notification.objects.create(
            recipient=self.owner, type=Notification.Type.MENTION, title="B", message="b", organization=self.org
        )

    def test_list_notifications(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("notifications:list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data["results"] if "results" in response.data else response.data
        self.assertEqual(len(data), 2)

    def test_unread_count(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("notifications:unread-count"))
        self.assertEqual(response.data["count"], 2)

    def test_mark_single_read(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(reverse("notifications:mark-read", args=[self.n1.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.n1.refresh_from_db()
        self.assertTrue(self.n1.is_read)

    def test_mark_all_read(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(reverse("notifications:mark-all-read"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Notification.objects.filter(recipient=self.owner, is_read=False).count(), 0)

    def test_user_cannot_mark_others_notification_read(self):
        other = make_user("otherend@example.com", "otherend")
        self.client.force_authenticate(other)
        response = self.client.post(reverse("notifications:mark-read", args=[self.n1.id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
