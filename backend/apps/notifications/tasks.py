from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.tasks.models import Task

from .models import Notification
from .services import notify


@shared_task
def check_upcoming_deadlines():
    """
    Runs daily (see CELERY_BEAT_SCHEDULE in settings). Notifies the
    assignee of any open task whose due_date is tomorrow. Skips tasks that
    already got a deadline notification today, so re-running the beat
    schedule (or a manual trigger) doesn't spam duplicates.
    """
    tomorrow = timezone.now().date() + timedelta(days=1)
    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)

    upcoming = Task.objects.filter(
        due_date=tomorrow, status__in=["TODO", "IN_PROGRESS", "IN_REVIEW"]
    ).select_related("assignee", "project", "project__organization")

    notified = 0
    for task in upcoming:
        if not task.assignee:
            continue

        already_notified_today = Notification.objects.filter(
            recipient=task.assignee,
            task=task,
            type=Notification.Type.TASK_DEADLINE_APPROACHING,
            created_at__gte=today_start,
        ).exists()
        if already_notified_today:
            continue

        notify(
            recipient=task.assignee,
            type=Notification.Type.TASK_DEADLINE_APPROACHING,
            title="Deadline approaching",
            message=f'"{task.title}" is due tomorrow.',
            organization=task.project.organization,
            project=task.project,
            task=task,
        )
        notified += 1

    return notified
