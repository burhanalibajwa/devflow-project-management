from rest_framework.exceptions import PermissionDenied

from apps.organizations.permissions import MANAGE_ORG_ROLES, get_membership


def require_team_manage_permission(user, team):
    """Team leader OR org owner/admin can manage a team; anyone else is denied."""
    if team.team_leader_id and team.team_leader_id == user.id:
        return
    membership = get_membership(user, team.organization)
    if membership is None or membership.role not in MANAGE_ORG_ROLES:
        raise PermissionDenied("You do not have permission to manage this team.")
