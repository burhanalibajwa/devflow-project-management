from .models import ActivityLog


def log_activity(*, organization, actor, verb, description, project=None, task=None):
    """
    Single entry point every app uses to record an audit event, so the
    shape of an ActivityLog row stays consistent no matter which app wrote
    it. Called from apps.projects, apps.tasks, apps.comments, and
    apps.attachments at the moments described in spec section 16.
    """
    return ActivityLog.objects.create(
        organization=organization,
        project=project,
        task=task,
        actor=actor,
        verb=verb,
        description=description,
    )
