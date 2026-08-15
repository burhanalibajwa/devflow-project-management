"""
Central place for organization-role permission logic. The `teams` and
`projects` apps import from here rather than duplicating role checks, so
the meaning of each role stays consistent across the whole platform.
"""
from rest_framework.exceptions import PermissionDenied

from .models import OrganizationMember

Role = OrganizationMember.Role

# Roles allowed to manage organization-level settings/members/teams.
MANAGE_ORG_ROLES = {Role.OWNER, Role.ADMIN}

# Roles allowed to create projects (per spec section 6: Owner, Admin, and
# Project Manager can all create projects).
CREATE_PROJECT_ROLES = {Role.OWNER, Role.ADMIN, Role.PROJECT_MANAGER}

# Roles that can only view, never modify.
READ_ONLY_ROLES = {Role.VIEWER}


def get_membership(user, organization):
    """Returns the OrganizationMember row for (user, organization) or None."""
    if not user or not user.is_authenticated:
        return None
    return (
        OrganizationMember.objects.filter(organization=organization, user=user)
        .select_related("user")
        .first()
    )


def require_membership(user, organization):
    """Raises 403 if the user isn't a member of the organization at all."""
    membership = get_membership(user, organization)
    if membership is None:
        raise PermissionDenied("You are not a member of this organization.")
    return membership


def require_role(user, organization, allowed_roles):
    """Raises 403 unless the user's org role is in allowed_roles."""
    membership = require_membership(user, organization)
    if membership.role not in allowed_roles:
        raise PermissionDenied("You do not have permission to perform this action.")
    return membership


def require_not_viewer(user, organization):
    """Raises 403 if the user's role is Viewer (read-only)."""
    membership = require_membership(user, organization)
    if membership.role in READ_ONLY_ROLES:
        raise PermissionDenied("Viewers cannot modify data.")
    return membership
