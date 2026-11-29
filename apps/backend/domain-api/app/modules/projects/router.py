import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import DBSession
from app.core.listing import SearchTerm, Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.modules.memberships.dependencies import AdminTenant, CurrentTenant, ProjectCreator
from app.modules.memberships.models import MembershipRole

from .dependencies import ProjectAdmin, ProjectViewer, project_not_found
from .exceptions import (
    AlreadyProjectMember,
    ProjectKeyAlreadyExists,
    ProjectMemberNotFound,
    ProjectNameAlreadyExists,
    ProjectNotFound,
    UserNotInOrganization,
)
from .models import ProjectRole, capped_project_role
from .schemas import (
    MyProjectRead,
    ProjectCreate,
    ProjectMemberAdd,
    ProjectMemberDetail,
    ProjectMemberRead,
    ProjectMemberRoleUpdate,
    ProjectSort,
    ProjectSummaryRead,
    ProjectUpdate,
)
from .service import ProjectService, my_project_read

# Projects of the active organization (X-Organization-Id).
# Creating: member (Project Manager) or admin; deleting: organization admin (or superadmin).
# Reading: project members of any role (organization admins see every project).
# Editing the project and its members: project admin (or organization admin).
router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)


def _key_conflict(exc: ProjectKeyAlreadyExists) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"A project with key '{exc.key}' already exists in this organization",
    )


def _name_conflict(exc: ProjectNameAlreadyExists) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"A project named '{exc.name}' already exists in this organization",
    )


def _member_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="User is not a member of this project",
    )


# Projects


@router.get("", response_model=Page[ProjectSummaryRead])
async def list_projects(
    tenant: CurrentTenant,
    pagination: Pagination,
    db: DBSession,
    sorting: Annotated[
        Sorting[ProjectSort], Depends(sorting_params(ProjectSort, ProjectSort.NAME))
    ],
    search: SearchTerm = None,
):
    """Projects visible to the current user, with their number of members and the
    user's role in each. ``search`` filters by name, key or description; by default
    they are sorted by name.

    Organization admins and Project Managers (the ``member`` role) see every project of the
    organization; the contributor ("Miembro") only the projects it belongs to."""
    items, total = await ProjectService(db).list_project_summaries(
        tenant.organization_id,
        tenant.user.user_id,
        only_member=not tenant.has_role(MembershipRole.MEMBER),
        limit=pagination.limit,
        offset=pagination.offset,
        search=search,
        sorting=sorting,
    )
    for item in items:
        item.role = capped_project_role(tenant.role, item.role)
    return Page.build(items, total, pagination)


@router.post("", response_model=MyProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(data: ProjectCreate, tenant: ProjectCreator, db: DBSession):
    """Creates a project. Any member of the organization may (the Project Manager role and
    above). The creator becomes its first project admin (unless it is a superadmin
    without membership in the organization)."""
    # A project member must be a member of the organization
    add_creator = tenant.role is not None
    try:
        project = await ProjectService(db).create_project(
            tenant.organization_id,
            data,
            actor_id=tenant.user.user_id,
            add_creator_as_admin=add_creator,
        )
    except ProjectKeyAlreadyExists as exc:
        raise _key_conflict(exc)
    except ProjectNameAlreadyExists as exc:
        raise _name_conflict(exc)
    await db.commit()
    return my_project_read(project, ProjectRole.ADMIN if add_creator else None)


@router.get("/{project_id}", response_model=MyProjectRead)
async def get_project(context: ProjectViewer):
    return my_project_read(context.project, context.role)


@router.patch("/{project_id}", response_model=MyProjectRead)
async def update_project(
    project_id: uuid.UUID, data: ProjectUpdate, context: ProjectAdmin, db: DBSession
):
    """Changes the name and/or description. The key cannot be changed."""
    try:
        project = await ProjectService(db).update_project(
            project_id,
            context.tenant.organization_id,
            data,
            actor_id=context.tenant.user.user_id,
        )
    except ProjectNotFound:
        raise project_not_found()
    except ProjectNameAlreadyExists as exc:
        raise _name_conflict(exc)
    await db.commit()
    return my_project_read(project, context.role)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: uuid.UUID, tenant: AdminTenant, db: DBSession) -> None:
    """Deletes the project and all its memberships."""
    try:
        await ProjectService(db).delete_project(project_id, tenant.organization_id)
    except ProjectNotFound:
        raise project_not_found()
    await db.commit()


# Members


@router.get("/{project_id}/members", response_model=list[ProjectMemberDetail])
async def list_project_members(project_id: uuid.UUID, context: ProjectViewer, db: DBSession):
    try:
        return await ProjectService(db).list_members(project_id, context.tenant.organization_id)
    except ProjectNotFound:
        raise project_not_found()


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_project_member(
    project_id: uuid.UUID, data: ProjectMemberAdd, context: ProjectAdmin, db: DBSession
):
    """Adds a user to the project with a role. The user must be a member of the
    active organization."""
    try:
        member = await ProjectService(db).add_member(
            project_id,
            context.tenant.organization_id,
            data.user_id,
            data.role,
            actor_id=context.tenant.user.user_id,
        )
    except ProjectNotFound:
        raise project_not_found()
    except UserNotInOrganization:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="User is not a member of this organization",
        )
    except AlreadyProjectMember:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this project",
        )
    await db.commit()
    return member


@router.patch("/{project_id}/members/{user_id}", response_model=ProjectMemberRead)
async def change_project_member_role(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    data: ProjectMemberRoleUpdate,
    context: ProjectAdmin,
    db: DBSession,
):
    try:
        member = await ProjectService(db).change_member_role(
            project_id, context.tenant.organization_id, user_id, data.role
        )
    except ProjectNotFound:
        raise project_not_found()
    except ProjectMemberNotFound:
        raise _member_not_found()
    await db.commit()
    return member


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_project_member(
    project_id: uuid.UUID, user_id: uuid.UUID, context: ProjectAdmin, db: DBSession
) -> None:
    try:
        await ProjectService(db).remove_member(
            project_id, context.tenant.organization_id, user_id, context.tenant.user.user_id
        )
    except ProjectNotFound:
        raise project_not_found()
    except ProjectMemberNotFound:
        raise _member_not_found()
    await db.commit()
