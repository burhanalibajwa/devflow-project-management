import secrets

from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import PasswordResetToken
from .serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    ProfileSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
)
from .token_serializers import DevFlowTokenObtainPairSerializer

User = get_user_model()

RESET_TOKEN_LIFETIME = timedelta(hours=1)


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — public endpoint, creates a new user."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth-sensitive"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": ProfileSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """POST /api/auth/login/ — email + password, returns access/refresh + user."""

    serializer_class = DevFlowTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth-sensitive"


class RefreshView(TokenRefreshView):
    """POST /api/auth/refresh/ — exchanges a refresh token for a new access token."""

    permission_classes = [permissions.AllowAny]


class LogoutView(APIView):
    """
    POST /api/auth/logout/  body: {"refresh": "<refresh_token>"}
    Blacklists the refresh token so it can no longer be used to mint new
    access tokens. The access token itself remains valid until it expires
    naturally (short lifetime by design — see SIMPLE_JWT settings).
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"detail": "refresh token is required."}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            token = RefreshToken(refresh)
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or already-expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/auth/me/ — the authenticated user's own profile."""

    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """POST /api/auth/password/change/ — requires current password."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Password updated successfully."})


class ForgotPasswordView(APIView):
    """
    POST /api/auth/password/forgot/  body: {"email": "..."}
    Always returns 200 regardless of whether the email exists, to avoid
    leaking which addresses are registered.
    """

    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth-sensitive"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            token_value = secrets.token_urlsafe(48)
            PasswordResetToken.objects.create(
                user=user,
                token=token_value,
                expires_at=timezone.now() + RESET_TOKEN_LIFETIME,
            )
            reset_link = f"{settings.CORS_ALLOWED_ORIGINS[0]}/reset-password?token={token_value}"
            send_mail(
                subject="Reset your DevFlow password",
                message=(
                    f"Hi {user.name},\n\n"
                    f"Use the link below to reset your DevFlow password. "
                    f"This link expires in 1 hour.\n\n{reset_link}\n\n"
                    f"If you didn't request this, you can ignore this email."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )

        return Response(
            {"detail": "If that email is registered, a reset link has been sent."}
        )


class ResetPasswordView(APIView):
    """POST /api/auth/password/reset/  body: {"token", "new_password", "new_password_confirm"}"""

    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth-sensitive"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Password reset successfully. You can now log in."})
