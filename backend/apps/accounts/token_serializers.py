from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


class DevFlowTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Standard SimpleJWT login (email + password, since USERNAME_FIELD =
    "email"), but the response also includes basic profile fields so the
    frontend doesn't need a second round-trip right after login.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        token["name"] = user.name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)

        if not self.user.is_active:
            raise serializers.ValidationError(
                {"detail": _("This account has been deactivated.")}
            )

        data["user"] = {
            "id": str(self.user.id),
            "name": self.user.name,
            "username": self.user.username,
            "email": self.user.email,
            "profile_image": (
                self.user.profile_image.url if self.user.profile_image else None
            ),
        }
        return data
