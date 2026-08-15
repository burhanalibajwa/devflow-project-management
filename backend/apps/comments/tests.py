from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

from .models import Comment

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class CommentTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("cowner@example.com", "cowner")
        self.member = make_user("cmember@example.com", "cmember")
        self.other_member = make_user("cmember2@example.com", "cmember2")
        self.viewer = make_user("cviewer@example.com", "cviewer")

        self.org = Organization.objects.create(name="CommentOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)
        OrganizationMember.objects.create(
            organization=self.org, user=self.other_member, role=OrganizationMember.Role.MEMBER
        )
        OrganizationMember.objects.create(organization=self.org, user=self.viewer, role=OrganizationMember.Role.VIEWER)

        self.project = Project.objects.create(organization=self.org, name="Comment Project")
        self.task = Task.objects.create(project=self.project, title="Commentable task", reporter=self.owner)


class CommentCreateTests(CommentTestBase):
    def test_member_can_comment(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            reverse("comments:list-create", args=[self.task.id]), {"content": "Looks good to me"}
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Comment.objects.filter(task=self.task, author=self.member).exists())

    def test_viewer_cannot_comment(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(reverse("comments:list-create", args=[self.task.id]), {"content": "Nope"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_empty_comment_rejected(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(reverse("comments:list-create", args=[self.task.id]), {"content": "   "})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_mention_parsing(self):
        comment = Comment.objects.create(task=self.task, author=self.member, content="hey @cowner check this")
        self.assertEqual(comment.mentioned_usernames(), {"cowner"})


class CommentEditDeleteTests(CommentTestBase):
    def setUp(self):
        super().setUp()
        self.comment = Comment.objects.create(task=self.task, author=self.member, content="Original")

    def test_author_can_edit_own_comment(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(reverse("comments:detail", args=[self.comment.id]), {"content": "Edited"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, "Edited")

    def test_other_user_cannot_edit_comment(self):
        self.client.force_authenticate(self.other_member)
        response = self.client.patch(reverse("comments:detail", args=[self.comment.id]), {"content": "Hacked"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_author_can_delete_own_comment(self):
        self.client.force_authenticate(self.member)
        response = self.client.delete(reverse("comments:detail", args=[self.comment.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_other_member_cannot_delete_comment(self):
        self.client.force_authenticate(self.other_member)
        response = self.client.delete(reverse("comments:detail", args=[self.comment.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_delete_any_comment(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(reverse("comments:detail", args=[self.comment.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
