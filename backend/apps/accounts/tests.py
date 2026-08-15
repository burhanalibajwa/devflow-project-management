from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import PasswordResetToken

User = get_user_model()


class RegisterTests(APITestCase):
    def test_register_creates_user_and_returns_tokens(self):
        url = reverse("accounts:register")
        payload = {
            "name": "Test User",
            "username": "testuser",
            "email": "test@example.com",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        response = self.client.post(url, payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertTrue(User.objects.filter(email="test@example.com").exists())

    def test_register_rejects_mismatched_passwords(self):
        url = reverse("accounts:register")
        payload = {
            "name": "Test User",
            "username": "testuser2",
            "email": "test2@example.com",
            "password": "StrongPass123!",
            "password_confirm": "Different123!",
        }
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user(email="dupe@example.com", username="dupe1", name="Dupe", password="StrongPass123!")
        url = reverse("accounts:register")
        payload = {
            "name": "Another",
            "username": "dupe2",
            "email": "dupe@example.com",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="login@example.com", username="loginuser", name="Login User", password="StrongPass123!"
        )

    def test_login_with_correct_credentials(self):
        url = reverse("accounts:login")
        response = self.client.post(url, {"email": "login@example.com", "password": "StrongPass123!"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["email"], "login@example.com")

    def test_login_with_wrong_password_fails(self):
        url = reverse("accounts:login")
        response = self.client.post(url, {"email": "login@example.com", "password": "WrongPass!"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_inactive_user_rejected(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        url = reverse("accounts:login")
        response = self.client.post(url, {"email": "login@example.com", "password": "StrongPass123!"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RefreshAndLogoutTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="refresh@example.com", username="refreshuser", name="Refresh User", password="StrongPass123!"
        )
        login = self.client.post(
            reverse("accounts:login"), {"email": "refresh@example.com", "password": "StrongPass123!"}
        )
        self.access = login.data["access"]
        self.refresh = login.data["refresh"]

    def test_refresh_returns_new_access_token(self):
        response = self.client.post(reverse("accounts:refresh"), {"refresh": self.refresh})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_logout_blacklists_refresh_token(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        response = self.client.post(reverse("accounts:logout"), {"refresh": self.refresh})
        self.assertEqual(response.status_code, status.HTTP_205_RESET_CONTENT)

        # Using the same refresh token again should now fail.
        retry = self.client.post(reverse("accounts:refresh"), {"refresh": self.refresh})
        self.assertEqual(retry.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_requires_authentication(self):
        response = self.client.post(reverse("accounts:logout"), {"refresh": self.refresh})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="profile@example.com", username="profileuser", name="Profile User", password="StrongPass123!"
        )
        login = self.client.post(
            reverse("accounts:login"), {"email": "profile@example.com", "password": "StrongPass123!"}
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def test_get_own_profile(self):
        response = self.client.get(reverse("accounts:me"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "profile@example.com")

    def test_update_own_profile(self):
        response = self.client.patch(reverse("accounts:me"), {"bio": "Hello world", "timezone": "Asia/Karachi"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.bio, "Hello world")
        self.assertEqual(self.user.timezone, "Asia/Karachi")

    def test_cannot_change_email_via_profile_update(self):
        response = self.client.patch(reverse("accounts:me"), {"email": "changed@example.com"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "profile@example.com")

    def test_profile_requires_authentication(self):
        self.client.credentials()
        response = self.client.get(reverse("accounts:me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PasswordChangeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="pwchange@example.com", username="pwchangeuser", name="PW User", password="OldPass123!"
        )
        login = self.client.post(
            reverse("accounts:login"), {"email": "pwchange@example.com", "password": "OldPass123!"}
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    def test_change_password_with_correct_current_password(self):
        response = self.client.post(
            reverse("accounts:password-change"),
            {
                "current_password": "OldPass123!",
                "new_password": "NewPass456!",
                "new_password_confirm": "NewPass456!",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass456!"))

    def test_change_password_with_wrong_current_password_fails(self):
        response = self.client.post(
            reverse("accounts:password-change"),
            {
                "current_password": "WrongOld!",
                "new_password": "NewPass456!",
                "new_password_confirm": "NewPass456!",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class PasswordResetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="forgot@example.com", username="forgotuser", name="Forgot User", password="OldPass123!"
        )

    def test_forgot_password_sends_email_and_always_returns_200(self):
        response = self.client.post(reverse("accounts:password-forgot"), {"email": "forgot@example.com"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(PasswordResetToken.objects.filter(user=self.user).exists())

    def test_forgot_password_unknown_email_still_returns_200(self):
        response = self.client.post(reverse("accounts:password-forgot"), {"email": "nobody@example.com"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_reset_password_with_valid_token(self):
        self.client.post(reverse("accounts:password-forgot"), {"email": "forgot@example.com"})
        token = PasswordResetToken.objects.get(user=self.user).token

        response = self.client.post(
            reverse("accounts:password-reset"),
            {"token": token, "new_password": "BrandNew123!", "new_password_confirm": "BrandNew123!"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("BrandNew123!"))

    def test_reset_password_with_invalid_token_fails(self):
        response = self.client.post(
            reverse("accounts:password-reset"),
            {"token": "not-a-real-token", "new_password": "BrandNew123!", "new_password_confirm": "BrandNew123!"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_token_cannot_be_reused(self):
        self.client.post(reverse("accounts:password-forgot"), {"email": "forgot@example.com"})
        token = PasswordResetToken.objects.get(user=self.user).token

        first = self.client.post(
            reverse("accounts:password-reset"),
            {"token": token, "new_password": "First123!", "new_password_confirm": "First123!"},
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        second = self.client.post(
            reverse("accounts:password-reset"),
            {"token": token, "new_password": "Second123!", "new_password_confirm": "Second123!"},
        )
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
