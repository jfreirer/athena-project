"""Roles of domain-api, with the same values and hierarchy.

Copied (not imported) because rag-api does not depend on domain-api's code. Keep
them in sync with app/modules/memberships/models.py and app/modules/projects/models.py
of domain-api.
"""

from enum import StrEnum


class MembershipRole(StrEnum):
    """Role of a user inside one organization."""

    ADMIN = "admin"
    MEMBER = "member"
    CONTRIBUTOR = "contributor"

    @property
    def level(self) -> int:
        return _MEMBERSHIP_LEVELS[self]

    def at_least(self, minimum: "MembershipRole") -> bool:
        return self.level >= minimum.level


_MEMBERSHIP_LEVELS: dict[MembershipRole, int] = {
    MembershipRole.CONTRIBUTOR: 5,
    MembershipRole.MEMBER: 10,
    MembershipRole.ADMIN: 20,
}


class ProjectRole(StrEnum):
    """Role of a user inside one project. Organization admins (and superadmins) have
    every role in every project of the organization."""

    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"

    @property
    def level(self) -> int:
        return _PROJECT_LEVELS[self]

    def at_least(self, minimum: "ProjectRole") -> bool:
        return self.level >= minimum.level


_PROJECT_LEVELS: dict[ProjectRole, int] = {
    ProjectRole.VIEWER: 10,
    ProjectRole.MEMBER: 20,
    ProjectRole.ADMIN: 30,
}


def capped_project_role(
    organization_role: MembershipRole | None, role: ProjectRole | None
) -> ProjectRole | None:
    """Same rule as domain-api (projects/models.py): a ``contributor`` of the organization
    works on its projects but never manages them, whatever role it was given in them."""
    if organization_role == MembershipRole.CONTRIBUTOR and role == ProjectRole.ADMIN:
        return ProjectRole.MEMBER
    return role
