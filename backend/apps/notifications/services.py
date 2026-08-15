import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Notification
from .serializers import NotificationSerializer

logger = logging.getLogger("django")


def notify(*, recipient, type, title, message, organization=None, project=None, task=None, actor=None):
    """
    Creates a Notification row and pushes it in real time to the
    recipient's `user_{id}` Channels group (see apps.notifications.consumers,
    wired up in Phase 1's asgi.py).

    `actor` is accepted so callers can pass the acting user and have this
    function silently no-op when someone would otherwise be notified about
    their own action (e.g. assigning a task to yourself).
    """
    if recipient is None:
        return None
    if actor is not None and actor.id == recipient.id:
        return None

    notification = Notification.objects.create(
        recipient=recipient,
        type=type,
        title=title,
        message=message,
        organization=organization,
        project=project,
        task=task,
    )
    _push_realtime(notification)
    return notification


def _push_realtime(notification):
    channel_layer = get_channel_layer()
    if channel_layer is None:
        # No CHANNEL_LAYERS configured (e.g. Redis unavailable in some dev
        # setups) — the notification is still saved to the DB and will show
        # up on next poll/login, it just won't push live.
        logger.warning("No channel layer configured; skipping real-time push.")
        return

    payload = NotificationSerializer(notification).data
    try:
        async_to_sync(channel_layer.group_send)(
            f"user_{notification.recipient_id}",
            {"type": "notification.message", "payload": payload},
        )
    except Exception:
        # Real-time push is best-effort — the notification is already saved,
        # so a Redis hiccup should never fail the request that triggered it.
        logger.exception("Failed to push notification over the channel layer.")
