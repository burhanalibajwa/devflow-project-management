from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.organizations.models import Organization, OrganizationMember
from apps.projects.models import Project
from apps.tasks.models import Task

from .models import Attachment

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class AttachmentTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("aowner@example.com", "aowner")
        self.member = make_user("amember@example.com", "amember")
        self.viewer = make_user("aviewer@example.com", "aviewer")

        self.org = Organization.objects.create(name="AttachOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)
        OrganizationMember.objects.create(organization=self.org, user=self.viewer, role=OrganizationMember.Role.VIEWER)

        self.project = Project.objects.create(organization=self.org, name="Attach Project")
        self.task = Task.objects.create(project=self.project, title="Task with files", reporter=self.owner)


class AttachmentUploadTests(AttachmentTestBase):
    def test_member_can_upload_allowed_file_type(self):
        self.client.force_authenticate(self.member)
        upload = SimpleUploadedFile("notes.pdf", b"%PDF-1.4 fake content", content_type="application/pdf")
        response = self.client.post(
            reverse("attachments:list-create", args=[self.task.id]), {"file": upload}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Attachment.objects.filter(task=self.task, original_filename="notes.pdf").exists())

    def test_disallowed_extension_rejected(self):
        self.client.force_authenticate(self.member)
        upload = SimpleUploadedFile("virus.exe", b"MZ fake exe", content_type="application/octet-stream")
        response = self.client.post(
            reverse("attachments:list-create", args=[self.task.id]), {"file": upload}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_viewer_cannot_upload(self):
        self.client.force_authenticate(self.viewer)
        upload = SimpleUploadedFile("notes.pdf", b"%PDF-1.4", content_type="application/pdf")
        response = self.client.post(
            reverse("attachments:list-create", args=[self.task.id]), {"file": upload}, format="multipart"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AttachmentDeleteTests(AttachmentTestBase):
    def setUp(self):
        super().setUp()
        self.attachment = Attachment.objects.create(
            task=self.task,
            uploaded_by=self.member,
            original_filename="doc.pdf",
            file_size=1024,
            content_type="application/pdf",
        )
        self.attachment.file.name = f"attachments/{self.task.id}/fake_doc.pdf"
        self.attachment.save()

    def test_uploader_can_delete_own_attachment(self):
        self.client.force_authenticate(self.member)
        response = self.client.delete(reverse("attachments:detail", args=[self.attachment.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_unrelated_member_cannot_delete_attachment(self):
        other = make_user("aother@example.com", "aother")
        OrganizationMember.objects.create(organization=self.org, user=other, role=OrganizationMember.Role.MEMBER)
        self.client.force_authenticate(other)
        response = self.client.delete(reverse("attachments:detail", args=[self.attachment.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_delete_any_attachment(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(reverse("attachments:detail", args=[self.attachment.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
