"""Permissions on content that belongs to the organization (``project_id`` null) or
to one of its projects: documents, folders and, later, search results.

Same rules as the rest of the application:
- read: organization content, any member (the "Miembro" role included); project content,
  any role in the project, or being an organization admin or Project Manager (who see
  every project).
- write: organization content, organization admins; project content, project
  members and admins (or organization admin).

Returns booleans; callers turn them into 404 (cannot read: no enumeration) or 403
(can read but not write).
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from .dependencies import TenantContext
from .repository import AccessRepository
from .roles import MembershipRole, ProjectRole, capped_project_role


class ContentAccess:
    def __init__(self, db: AsyncSession, tenant: TenantContext):
        self.tenant = tenant
        self.repository = AccessRepository(db)
        self._roles: dict[uuid.UUID, ProjectRole | None] = {}
        self._projects: dict[uuid.UUID, bool] = {}

    @property
    def is_organization_admin(self) -> bool:
        return self.tenant.has_role(MembershipRole.ADMIN)

    async def project_exists(self, project_id: uuid.UUID) -> bool:
        if project_id not in self._projects:
            self._projects[project_id] = await self.repository.project_exists(
                project_id, self.tenant.organization_id
            )
        return self._projects[project_id]

    async def project_role(self, project_id: uuid.UUID) -> ProjectRole | None:
        if project_id not in self._roles:
            self._roles[project_id] = capped_project_role(
                self.tenant.role,
                await self.repository.get_project_role(
                    project_id, self.tenant.user.user_id, self.tenant.organization_id
                ),
            )
        return self._roles[project_id]

    async def can_read(self, project_id: uuid.UUID | None) -> bool:
        if project_id is None:
            # The tenant context already guarantees membership (or superadmin)
            return True
        if not await self.project_exists(project_id):
            return False
        return (
            self.tenant.has_role(MembershipRole.MEMBER)
            or await self.project_role(project_id) is not None
        )

    async def can_write(self, project_id: uuid.UUID | None) -> bool:
        if project_id is not None and not await self.project_exists(project_id):
            return False
        if self.is_organization_admin:
            return True
        if project_id is None:
            return False
        role = await self.project_role(project_id)
        return role is not None and role.at_least(ProjectRole.MEMBER)
