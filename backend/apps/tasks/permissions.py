from rest_framework.exceptions import PermissionDenied

from apps.organizations.permissions import (
    CREATE_PROJECT_ROLES,
    MANAGE_ORG_ROLES,
    READ_ONLY_ROLES,
    get_membership,
)


def require_project_membership(user, project):
    """Anyone in the project's organization can view/interact with its tasks,
    except Viewers who are read-only (enforced separately per-action)."""
    membership = get_membership(user, project.organization)
    if membership is None:
        raise PermissionDenied("You are not a member of this project's organization.")
    return membership


def require_can_write_task(user, project):
    """
    Any non-Viewer organization member can create/edit tasks and move them
    on the Kanban board (Team Member role and above, per spec section 6).
    """
    membership = require_project_membership(user, project)
    if membership.role in READ_ONLY_ROLES:
        raise PermissionDenied("Viewers cannot modify tasks.")
    return membership


def require_can_delete_task(user, project):
    """Only Owner/Admin/Project Manager roles, or the project's own manager, may delete a task."""
    if project.project_manager_id and project.project_manager_id == user.id:
        return
    membership = get_membership(user, project.organization)
    if membership is None or membership.role not in (MANAGE_ORG_ROLES | CREATE_PROJECT_ROLES):
        raise PermissionDenied("You do not have permission to delete this task.")
