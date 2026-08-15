from rest_framework.exceptions import PermissionDenied

from apps.organizations.permissions import CREATE_PROJECT_ROLES, MANAGE_ORG_ROLES, get_membership


def require_can_create_project(user, organization):
    """Owner, Admin, or Project Manager org roles may create projects."""
    membership = get_membership(user, organization)
    if membership is None or membership.role not in CREATE_PROJECT_ROLES:
        raise PermissionDenied("You do not have permission to create projects in this organization.")
    return membership


def require_can_manage_project(user, project):
    """The assigned project manager OR org owner/admin can manage a project."""
    if project.project_manager_id and project.project_manager_id == user.id:
        return
    membership = get_membership(user, project.organization)
    if membership is None or membership.role not in MANAGE_ORG_ROLES:
        raise PermissionDenied("You do not have permission to manage this project.")
