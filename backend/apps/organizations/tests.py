from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Organization, OrganizationMember

User = get_user_model()


def make_user(email, username):
    return User.objects.create_user(email=email, username=username, name=username.title(), password="StrongPass123!")


class OrganizationCreateTests(APITestCase):
    def setUp(self):
        self.owner = make_user("owner@example.com", "owner")
        self.client.force_authenticate(self.owner)

    def test_create_organization_makes_creator_owner(self):
        url = reverse("organizations:list-create")
        response = self.client.post(url, {"name": "Acme Inc", "description": "desc"})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        org = Organization.objects.get(name="Acme Inc")
        self.assertEqual(org.owner, self.owner)
        membership = OrganizationMember.objects.get(organization=org, user=self.owner)
        self.assertEqual(membership.role, OrganizationMember.Role.OWNER)

    def test_list_only_returns_orgs_user_belongs_to(self):
        self.client.post(reverse("organizations:list-create"), {"name": "Mine"})

        other_owner = make_user("other@example.com", "otherowner")
        Organization.objects.create(name="NotMine", owner=other_owner)

        response = self.client.get(reverse("organizations:list-create"))
        names = [o["name"] for o in response.data]
        self.assertIn("Mine", names)
        self.assertNotIn("NotMine", names)


class OrganizationPermissionTests(APITestCase):
    def setUp(self):
        self.owner = make_user("owner2@example.com", "owner2")
        self.admin = make_user("admin2@example.com", "admin2")
        self.member = make_user("member2@example.com", "member2")
        self.outsider = make_user("outsider@example.com", "outsider")

        self.org = Organization.objects.create(name="TestOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.admin, role=OrganizationMember.Role.ADMIN)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)

    def test_non_member_cannot_view_organization(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(reverse("organizations:detail", args=[self.org.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_member_can_view_but_not_update(self):
        self.client.force_authenticate(self.member)
        get_resp = self.client.get(reverse("organizations:detail", args=[self.org.id]))
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)

        patch_resp = self.client.patch(reverse("organizations:detail", args=[self.org.id]), {"name": "Hacked"})
        self.assertEqual(patch_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_update_organization(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(reverse("organizations:detail", args=[self.org.id]), {"name": "Renamed"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.org.refresh_from_db()
        self.assertEqual(self.org.name, "Renamed")

    def test_only_owner_can_delete_organization(self):
        self.client.force_authenticate(self.admin)
        response = self.client.delete(reverse("organizations:detail", args=[self.org.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.owner)
        response = self.client.delete(reverse("organizations:detail", args=[self.org.id]))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class OrganizationMemberTests(APITestCase):
    def setUp(self):
        self.owner = make_user("owner3@example.com", "owner3")
        self.admin = make_user("admin3@example.com", "admin3")
        self.member = make_user("member3@example.com", "member3")
        self.newperson = make_user("newperson@example.com", "newperson")

        self.org = Organization.objects.create(name="MemberOrg", owner=self.owner)
        OrganizationMember.objects.create(organization=self.org, user=self.owner, role=OrganizationMember.Role.OWNER)
        OrganizationMember.objects.create(organization=self.org, user=self.admin, role=OrganizationMember.Role.ADMIN)
        OrganizationMember.objects.create(organization=self.org, user=self.member, role=OrganizationMember.Role.MEMBER)

    def test_admin_can_add_member_by_email(self):
        self.client.force_authenticate(self.admin)
        url = reverse("organizations:member-list-create", args=[self.org.id])
        response = self.client.post(url, {"email": "newperson@example.com", "role": "MEMBER"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            OrganizationMember.objects.filter(organization=self.org, user=self.newperson).exists()
        )

    def test_member_cannot_add_member(self):
        self.client.force_authenticate(self.member)
        url = reverse("organizations:member-list-create", args=[self.org.id])
        response = self.client.post(url, {"email": "newperson@example.com"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_add_duplicate_member(self):
        self.client.force_authenticate(self.admin)
        url = reverse("organizations:member-list-create", args=[self.org.id])
        response = self.client.post(url, {"email": "member3@example.com"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_member_unknown_email_fails(self):
        self.client.force_authenticate(self.admin)
        url = reverse("organizations:member-list-create", args=[self.org.id])
        response = self.client.post(url, {"email": "ghost@example.com"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_member_can_leave_organization(self):
        self.client.force_authenticate(self.member)
        membership = OrganizationMember.objects.get(organization=self.org, user=self.member)
        url = reverse("organizations:member-detail", args=[self.org.id, membership.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(OrganizationMember.objects.filter(id=membership.id).exists())

    def test_owner_membership_cannot_be_removed(self):
        self.client.force_authenticate(self.admin)
        owner_membership = OrganizationMember.objects.get(organization=self.org, user=self.owner)
        url = reverse("organizations:member-detail", args=[self.org.id, owner_membership.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_change_member_role(self):
        self.client.force_authenticate(self.admin)
        membership = OrganizationMember.objects.get(organization=self.org, user=self.member)
        url = reverse("organizations:member-detail", args=[self.org.id, membership.id])
        response = self.client.patch(url, {"role": "PROJECT_MANAGER"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        membership.refresh_from_db()
        self.assertEqual(membership.role, "PROJECT_MANAGER")
