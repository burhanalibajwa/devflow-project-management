from rest_framework.exceptions import PermissionDenied

from apps.organizations.permissions import MANAGE_ORG_ROLES, get_membership
from apps.tasks.permissions import require_can_write_task


def require_can_comment(user, project):
    """Any non-Viewer organization member can comment on a task."""
    require_can_write_task(user, project)


def require_can_edit_comment(user, comment):
    """Only the comment's own author can edit it."""
    if comment.author_id != user.id:
        raise PermissionDenied("You can only edit your own comments.")


def require_can_delete_comment(user, comment):
    """The author, or org owner/admin, can delete a comment."""
    if comment.author_id == user.id:
        return
    membership = get_membership(user, comment.task.project.organization)
    if membership is None or membership.role not in MANAGE_ORG_ROLES:
        raise PermissionDenied("You do not have permission to delete this comment.")
