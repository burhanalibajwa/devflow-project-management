from django_filters import rest_framework as django_filters
from rest_framework import generics, permissions

from .models import ActivityLog
from .serializers import ActivityLogSerializer


class ActivityLogListView(generics.ListAPIView):
    """GET /api/activity/?organization=&project=&task= — read-only audit timeline."""

    serializer_class = ActivityLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [django_filters.DjangoFilterBackend]
    filterset_fields = ["organization", "project", "task"]

    def get_queryset(self):
        return (
            ActivityLog.objects.filter(organization__members__user=self.request.user)
            .distinct()
            .select_related("actor", "organization", "project", "task")
        )
