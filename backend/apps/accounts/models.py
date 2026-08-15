import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone as dj_timezone

from .managers import UserManager

username_validator = RegexValidator(
    regex=r"^[a-zA-Z0-9_.-]+$",
    message="Username may only contain letters, numbers, underscores, dots, and hyphens.",
)


def user_profile_image_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"profile_images/{instance.id}.{ext}"


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model. Email is the login identifier (USERNAME_FIELD);
    `username` is a separate unique handle used for @mentions and display.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(max_length=150)
    username = models.CharField(
        max_length=30, unique=True, validators=[username_validator]
    )
    email = models.EmailField(unique=True)

    profile_image = models.ImageField(
        upload_to=user_profile_image_path, blank=True, null=True
    )
    bio = models.TextField(max_length=500, blank=True, default="")
    timezone = models.CharField(max_length=64, default="UTC")

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(default=dj_timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "name"]

    class Meta:
        db_table = "accounts_user"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["username"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.email})"

    def get_full_name(self):
        return self.name

    def get_short_name(self):
        return self.username


class PasswordResetToken(models.Model):
    """
    Single-use, time-limited token issued for the forgot-password flow.
    A random opaque token is emailed to the user (never the token's DB id).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.CharField(max_length=128, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_password_reset_token"
        indexes = [models.Index(fields=["token"])]

    @property
    def is_valid(self):
        return self.used_at is None and dj_timezone.now() < self.expires_at

    def __str__(self):
        return f"Reset token for {self.user.email}"
