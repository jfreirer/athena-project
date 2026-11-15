import uuid
from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting, SortOrder, contains, order_by
from app.modules.users.models import User

from .models import Project, ProjectMember, ProjectRole
from .schemas import ProjectSort

DEFAULT_PROJECT_SORTING = Sorting(ProjectSort.NAME, SortOrder.ASC)


class ProjectRepository:
    """Data access for projects and their members.

    Every query filters by organization_id (tenant isolation). Never commits:
    transactions are owned by the caller.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # Projects

    def _visible_projects(
        self, organization_id: uuid.UUID, only_member: uuid.UUID | None, search: str | None = None
    ):
        """Filter of the projects of the organization, optionally only those where
        ``only_member`` (a user_id) is a project member, and whose name, key or
        description contains ``search``."""
        conditions = [
            Project.organization_id == organization_id,
            contains(search, Project.name, Project.key, Project.description),
        ]
        if only_member is not None:
            conditions.append(
                select(ProjectMember.project_member_id)
                .where(
                    ProjectMember.project_id == Project.project_id,
                    ProjectMember.organization_id == Project.organization_id,
                    ProjectMember.user_id == only_member,
                )
                .exists()
            )
        return conditions

    def visible_project_ids(
        self, organization_id: uuid.UUID, only_member: uuid.UUID | None
    ):
        """Subquery with the ids of the projects of the organization (only those of
        ``only_member`` if given), to filter other tables by."""
        return select(Project.project_id).where(
            *self._visible_projects(organization_id, only_member)
        )

    async def list_for_user(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        *,
        only_member: bool,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[ProjectSort] = DEFAULT_PROJECT_SORTING,
    ) -> Sequence[Row[tuple[Project, int, ProjectRole | None]]]:
        """One page of projects, each with its number of members and the role of
        ``user_id`` in it (None if not a member).

        ``only_member``: only the projects where ``user_id`` is a member.
        """
        member_count = (
            select(func.count())
            .where(
                ProjectMember.project_id == Project.project_id,
                ProjectMember.organization_id == Project.organization_id,
            )
            .scalar_subquery()
        )
        user_role = (
            select(ProjectMember.role)
            .where(
                ProjectMember.project_id == Project.project_id,
                ProjectMember.organization_id == Project.organization_id,
                ProjectMember.user_id == user_id,
            )
            .scalar_subquery()
        )
        name = func.lower(Project.name)
        columns = {
            ProjectSort.NAME: name,
            ProjectSort.KEY: Project.key,
            ProjectSort.MEMBER_COUNT: (member_count, name),
            ProjectSort.CREATED_AT: Project.created_at,
        }
        result = await self.db.execute(
            select(Project, member_count, user_role)
            .where(
                *self._visible_projects(
                    organization_id, user_id if only_member else None, search
                )
            )
            # project_id breaks ties so pages are stable
            .order_by(*order_by(columns[sorting.sort], sorting.order, Project.project_id))
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count_for_user(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        *,
        only_member: bool,
        search: str | None = None,
    ) -> int:
        result = await self.db.execute(
            select(func.count()).where(
                *self._visible_projects(
                    organization_id, user_id if only_member else None, search
                )
            )
        )
        return result.scalar_one()

    async def get(self, project_id: uuid.UUID, organization_id: uuid.UUID) -> Project | None:
        result = await self.db.execute(
            select(Project).where(
                Project.project_id == project_id,
                Project.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_key(self, organization_id: uuid.UUID, key: str) -> Project | None:
        """Keys are stored uppercase (see ProjectKey)."""
        result = await self.db.execute(
            select(Project).where(
                Project.organization_id == organization_id,
                Project.key == key.upper(),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, organization_id: uuid.UUID, name: str) -> Project | None:
        """Case-insensitive lookup, consistent with uq_projects_organization_name."""
        result = await self.db.execute(
            select(Project).where(
                Project.organization_id == organization_id,
                func.lower(Project.name) == name.lower(),
            )
        )
        return result.scalar_one_or_none()

    async def add(self, project: Project) -> Project:
        self.db.add(project)
        await self.db.flush()
        return project

    async def delete(self, project: Project) -> None:
        # Members are removed by the database (ON DELETE CASCADE)
        await self.db.delete(project)
        await self.db.flush()

    # Members

    async def list_members(
        self, project_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Sequence[Row[tuple[User, ProjectMember]]]:
        result = await self.db.execute(
            select(User, ProjectMember)
            .join(ProjectMember, ProjectMember.user_id == User.user_id)
            .where(
                ProjectMember.project_id == project_id,
                ProjectMember.organization_id == organization_id,
            )
            .order_by(func.lower(func.coalesce(User.full_name, User.email)), User.email)
        )
        return result.all()

    async def get_member(
        self, project_id: uuid.UUID, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> ProjectMember | None:
        result = await self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
                ProjectMember.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_member(self, member: ProjectMember) -> ProjectMember:
        self.db.add(member)
        await self.db.flush()
        return member

    async def delete_member(self, member: ProjectMember) -> None:
        await self.db.delete(member)
        await self.db.flush()
