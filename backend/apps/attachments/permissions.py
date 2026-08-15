from rest_framework.exceptions import PermissionDenied

from apps.organizations.permissions import MANAGE_ORG_ROLES, get_membership
from apps.tasks.permissions import require_can_write_task  # noqa: F401 (re-exported for upload checks)


def require_can_delete_attachment(user, attachment):
    """The uploader, the project's manager, or org owner/admin may delete an attachment."""
    if attachment.uploaded_by_id and attachment.uploaded_by_id == user.id:
        return
    project = attachment.task.project
    if project.project_manager_id and project.project_manager_id == user.id:
        return
    membership = get_membership(user, project.organization)
    if membership is None or membership.role not in MANAGE_ORG_ROLES:
        raise PermissionDenied("You do not have permission to delete this attachment.")
