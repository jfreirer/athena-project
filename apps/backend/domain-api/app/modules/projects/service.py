import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting
from app.modules.activity.recorder import record_unassignment
from app.modules.memberships.service import MembershipService
from app.modules.users.models import User
from app.modules.users.service import UserService


from .exceptions import (
    AlreadyProjectMember,
    ProjectKeyAlreadyExists,
    ProjectMemberNotFound,
    ProjectNameAlreadyExists,
    ProjectNotFound,
    UserNotInOrganization,
)
from .models import Project, ProjectMember, ProjectRole
from .repository import DEFAULT_PROJECT_SORTING, ProjectRepository
from .schemas import (
    MyProjectRead,
    ProjectCreate,
    ProjectMemberDetail,
    ProjectMemberRead,
    ProjectRead,
    ProjectSort,
    ProjectSummaryRead,
    ProjectUpdate,
)


def _member_read(user: User, member: ProjectMember) -> ProjectMemberRead:
    return ProjectMemberRead(
        user_id=user.user_id,
        email=user.email,
        full_name=user.full_name,
        role=member.role,
        added_at=member.created_at,
        added_by=member.added_by,
    )


def my_project_read(project: Project, role: ProjectRole | None) -> MyProjectRead:
    return MyProjectRead(**ProjectRead.model_validate(project).model_dump(), role=role)


class ProjectService:
    """Project use cases, always within one organization (tenant).

    A project of another organization is reported as not found. Authorization
    (who may do what) is decided by the caller with ``get_access``. Only flushes:
    the caller (router/script) commits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = ProjectRepository(db)
        self.memberships = MembershipService(db)
        self.users = UserService(db)

    # Projects

    async def list_project_summaries(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        *,
        only_member: bool,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[ProjectSort] = DEFAULT_PROJECT_SORTING,
    ) -> tuple[list[ProjectSummaryRead], int]:
        """One page of projects with their number of members and the role of
        ``user_id`` in each, and the total number of matching projects.

        ``only_member``: only the projects ``user_id`` is a member of.
        ``search``: name, key or description contains it.
        """
        rows = await self.repository.list_for_user(
            organization_id,
            user_id,
            only_member=only_member,
            limit=limit,
            offset=offset,
            search=search,
            sorting=sorting,
        )
        total = await self.repository.count_for_user(
            organization_id, user_id, only_member=only_member, search=search
        )
        items = [
            ProjectSummaryRead(
                **my_project_read(project, role).model_dump(), member_count=count
            )
            for project, count, role in rows
        ]
        return items, total

    async def get_project(self, project_id: uuid.UUID, organization_id: uuid.UUID) -> Project:
        project = await self.repository.get(project_id, organization_id)
        if project is None:
            raise ProjectNotFound(project_id)
        return project

    async def get_access(
        self, project_id: uuid.UUID, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> tuple[Project, ProjectRole | None]:
        """The project and the role of ``user_id`` in it (None if not a member)."""
        project = await self.get_project(project_id, organization_id)
        member = await self.repository.get_member(project_id, user_id, organization_id)
        return project, member.role if member is not None else None

    async def create_project(
        self,
        organization_id: uuid.UUID,
        data: ProjectCreate,
        actor_id: uuid.UUID,
        *,
        add_creator_as_admin: bool,
    ) -> Project:
        """Creates the project. With ``add_creator_as_admin``
        the creator becomes its first project admin (requires the creator to be a
        member of the organization)."""
        if await self.repository.get_by_key(organization_id, data.key) is not None:
            raise ProjectKeyAlreadyExists(data.key)
        if await self.repository.get_by_name(organization_id, data.name) is not None:
            raise ProjectNameAlreadyExists(data.name)

        project = Project(
            organization_id=organization_id,
            key=data.key,
            name=data.name,
            description=data.description,
            # On creation the last editor is the creator (as updated_at == created_at)
            created_by=actor_id,
            updated_by=actor_id,
        )
        try:
            # Savepoint: a concurrent duplicate must not invalidate the caller's transaction
            async with self.db.begin_nested():
                await self.repository.add(project)
                if add_creator_as_admin:
                    await self.repository.add_member(
                        ProjectMember(
                            project_id=project.project_id,
                            user_id=actor_id,
                            organization_id=organization_id,
                            role=ProjectRole.ADMIN,
                            added_by=actor_id,
                        )
                    )
        except IntegrityError as exc:
            # Lost a race with a concurrent creation: report which value collided
            if await self.repository.get_by_key(organization_id, data.key) is not None:
                raise ProjectKeyAlreadyExists(data.key) from exc
            if await self.repository.get_by_name(organization_id, data.name) is not None:
                raise ProjectNameAlreadyExists(data.name) from exc
            raise

        await self.db.refresh(project)  # load server-side defaults (timestamps)
        return project

    async def update_project(
        self,
        project_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: ProjectUpdate,
        actor_id: uuid.UUID,
    ) -> Project:
        project = await self.get_project(project_id, organization_id)
        # Only values that actually differ: a no-op PATCH must not touch updated_by/updated_at
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if getattr(project, field) != value
        }
        if not changes:
            return project

        new_name = changes.get("name")
        if new_name is not None:
            existing = await self.repository.get_by_name(organization_id, new_name)
            # Renaming a project to a different casing of its own name is allowed
            if existing is not None and existing.project_id != project.project_id:
                raise ProjectNameAlreadyExists(new_name)

        try:
            async with self.db.begin_nested():
                for field, value in changes.items():
                    setattr(project, field, value)
                project.updated_by = actor_id
                await self.db.flush()
        except IntegrityError as exc:
            raise ProjectNameAlreadyExists(new_name or project.name) from exc

        await self.db.refresh(project)  # load updated_at
        return project

    async def delete_project(self, project_id: uuid.UUID, organization_id: uuid.UUID) -> None:
        project = await self.get_project(project_id, organization_id)
        await self.repository.delete(project)

    # Members

    async def list_members(
        self, project_id: uuid.UUID, organization_id: uuid.UUID
    ) -> list[ProjectMemberDetail]:
        await self.get_project(project_id, organization_id)
        rows = await self.repository.list_members(project_id, organization_id)
        teams = await self.memberships.teams_of_members(
            organization_id, [user.user_id for user, _ in rows]
        )
        return [
            ProjectMemberDetail(
                **_member_read(user, member).model_dump(),
                teams=teams.get(user.user_id, []),
            )
            for user, member in rows
        ]

    async def add_member(
        self,
        project_id: uuid.UUID,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        role: ProjectRole,
        actor_id: uuid.UUID,
    ) -> ProjectMemberRead:
        await self.get_project(project_id, organization_id)

        # Early check for a clear error; the composite FK to memberships is the real guarantee
        if await self.memberships.get_membership(user_id, organization_id) is None:
            raise UserNotInOrganization(user_id)
        if await self.repository.get_member(project_id, user_id, organization_id) is not None:
            raise AlreadyProjectMember(user_id, project_id)

        member = ProjectMember(
            project_id=project_id,
            user_id=user_id,
            organization_id=organization_id,
            role=role,
            added_by=actor_id,
        )
        try:
            async with self.db.begin_nested():
                await self.repository.add_member(member)
        except IntegrityError as exc:
            # Lost a race: either a concurrent insert of the same member (unique)
            # or the user left the organization meanwhile (FK)
            if await self.repository.get_member(project_id, user_id, organization_id) is not None:
                raise AlreadyProjectMember(user_id, project_id) from exc
            raise UserNotInOrganization(user_id) from exc

        await self.db.refresh(member)
        user = await self.users.get_by_id(user_id)
        assert user is not None  # guaranteed by the FK users <- memberships <- project_members
        return _member_read(user, member)

    async def change_member_role(
        self,
        project_id: uuid.UUID,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        role: ProjectRole,
    ) -> ProjectMemberRead:
        await self.get_project(project_id, organization_id)
        member = await self.repository.get_member(project_id, user_id, organization_id)
        if member is None:
            raise ProjectMemberNotFound(user_id, project_id)

        if member.role != role:
            member.role = role
            await self.db.flush()
            await self.db.refresh(member)

        user = await self.users.get_by_id(user_id)
        assert user is not None
        return _member_read(user, member)

    async def remove_member(
        self,
        project_id: uuid.UUID,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        """The database unassigns its tasks; that goes to their history first."""
        await self.get_project(project_id, organization_id)
        member = await self.repository.get_member(project_id, user_id, organization_id)
        if member is None:
            raise ProjectMemberNotFound(user_id, project_id)
        await record_unassignment(self.db, organization_id, user_id, actor_id, project_id)
        await self.repository.delete_member(member)
