"""Read-only access to the core tables needed for authentication and permissions.

rag-api never writes them (domain-api owns them): see app/core/external_tables.py.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.external_tables import (
    memberships,
    organizations,
    project_members,
    projects,
    users,
)

from .roles import MembershipRole, ProjectRole


@dataclass(frozen=True, slots=True)
class AuthUser:
    """The authenticated user (only what rag-api needs of core.users)."""

    user_id: uuid.UUID
    disabled: bool
    is_superadmin: bool


class AccessRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user(self, user_id: uuid.UUID) -> AuthUser | None:
        row = (
            await self.db.execute(
                select(users.c.user_id, users.c.disabled, users.c.is_superadmin).where(
                    users.c.user_id == user_id
                )
            )
        ).one_or_none()
        return AuthUser(*row) if row is not None else None

    async def organization_exists(self, organization_id: uuid.UUID) -> bool:
        result = await self.db.execute(
            select(organizations.c.organization_id).where(
                organizations.c.organization_id == organization_id
            )
        )
        return result.scalar_one_or_none() is not None

    async def get_membership_role(
        self, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> MembershipRole | None:
        role = (
            await self.db.execute(
                select(memberships.c.role).where(
                    memberships.c.user_id == user_id,
                    memberships.c.organization_id == organization_id,
                )
            )
        ).scalar_one_or_none()
        return MembershipRole(role) if role is not None else None

    async def project_exists(self, project_id: uuid.UUID, organization_id: uuid.UUID) -> bool:
        result = await self.db.execute(
            select(projects.c.project_id).where(
                projects.c.project_id == project_id,
                projects.c.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none() is not None

    async def get_project_role(
        self, project_id: uuid.UUID, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> ProjectRole | None:
        role = (
            await self.db.execute(
                select(project_members.c.role).where(
                    project_members.c.project_id == project_id,
                    project_members.c.user_id == user_id,
                    project_members.c.organization_id == organization_id,
                )
            )
        ).scalar_one_or_none()
        return ProjectRole(role) if role is not None else None

    async def list_project_ids(self, organization_id: uuid.UUID) -> list[uuid.UUID]:
        result = await self.db.execute(
            select(projects.c.project_id).where(projects.c.organization_id == organization_id)
        )
        return list(result.scalars())

    async def list_member_project_ids(
        self, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> list[uuid.UUID]:
        result = await self.db.execute(
            select(project_members.c.project_id).where(
                project_members.c.user_id == user_id,
                project_members.c.organization_id == organization_id,
            )
        )
        return list(result.scalars())
