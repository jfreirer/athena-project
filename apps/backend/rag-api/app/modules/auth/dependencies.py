"""Authentication and authorization dependencies.

rag-api validates the same JWTs as domain-api and applies **the same access rules**
(see domain-api: app/modules/auth/dependencies.py, memberships/dependencies.py and
projects/dependencies.py). Any change to those rules must be replicated here; the
parity is covered by tests/test_auth.py.

Organization level:
- superadmin (``users.is_superadmin``): everything, in every organization, even
  without a membership.
- admin (membership role): everything inside its organizations.
- member (membership role): limited access inside its organizations.

Project level, on top of the organization one:
- organization admin / superadmin: every project of the organization, even
  without a project role.
- project admin / member / viewer: their role in the project.
- organization member without a project role: the project does not exist for
  them (404, no enumeration).

Use these aliases in routers instead of checking roles by hand:
- ``CurrentUser``: authenticated, active user.
- ``SuperadminUser``: the platform superadmin (no organization needed).
- ``CurrentTenant``: any member of the active organization (or a superadmin).
- ``AdminTenant``: admin of the active organization (or a superadmin).
- ``ProjectCreator``: who may create projects, so also plan them: the ``member`` role
  ("Project Manager" in the UI) and above. Same rule as domain-api.
- ``ProjectViewer`` / ``ProjectContributor`` / ``ProjectAdmin``: read the
  ``project_id`` path parameter.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import DBSession
from app.core.security import decode_jwt

from .repository import AccessRepository, AuthUser
from .roles import MembershipRole, ProjectRole, capped_project_role

# Tokens are issued by domain-api (POST /auth/token there)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=True)


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


# USER


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], db: DBSession
) -> AuthUser:
    try:
        claims = decode_jwt(token)
        user_id = uuid.UUID(str(claims["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise _invalid_credentials()

    user = await AccessRepository(db).get_user(user_id)
    if user is None:
        raise _invalid_credentials()
    # Covers users disabled while still holding a valid token
    if user.disabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return user


CurrentUser = Annotated[AuthUser, Depends(get_current_user)]


async def require_superadmin(user: CurrentUser) -> AuthUser:
    if not user.is_superadmin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Requires the platform superadmin"
        )
    return user


# Platform-wide settings: no organization involved
SuperadminUser = Annotated[AuthUser, Depends(require_superadmin)]


# ORGANIZATION (TENANT)


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Who is acting (user), in which tenant (organization_id) and with which role."""

    user: AuthUser
    organization_id: uuid.UUID
    # None only for a superadmin acting in an organization it does not belong to
    role: MembershipRole | None

    @property
    def is_superadmin(self) -> bool:
        return self.user.is_superadmin

    def has_role(self, minimum: MembershipRole) -> bool:
        """A superadmin has every role in every organization."""
        if self.is_superadmin:
            return True
        return self.role is not None and self.role.at_least(minimum)


async def get_tenant_context(
    current_user: CurrentUser,
    db: DBSession,
    x_organization_id: Annotated[
        str | None,
        Header(description="Active organization (tenant) for this request"),
    ] = None,
) -> TenantContext:
    if not x_organization_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Missing X-Organization-Id header"
        )
    try:
        organization_id = uuid.UUID(x_organization_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid X-Organization-Id header"
        )

    repository = AccessRepository(db)
    role = await repository.get_membership_role(current_user.user_id, organization_id)
    if role is not None:
        return TenantContext(user=current_user, organization_id=organization_id, role=role)

    if current_user.is_superadmin:
        # A superadmin can already list every organization, so a 404 leaks nothing
        if not await repository.organization_exists(organization_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
            )
        return TenantContext(user=current_user, organization_id=organization_id, role=None)

    # Same answer whether the organization exists or not (no tenant enumeration)
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this organization"
    )


CurrentTenant = Annotated[TenantContext, Depends(get_tenant_context)]


def require_role(minimum: MembershipRole) -> Callable[..., Awaitable[TenantContext]]:
    """Dependency factory: ``Depends(require_role(MembershipRole.ADMIN))``.
    A superadmin always passes."""

    async def check_role(tenant: CurrentTenant) -> TenantContext:
        if not tenant.has_role(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{minimum}' or higher",
            )
        return tenant

    return check_role


AdminTenant = Annotated[TenantContext, Depends(require_role(MembershipRole.ADMIN))]
# Same rule as ``ProjectCreator`` in domain-api (memberships/dependencies.py): keep both in sync
ProjectCreator = Annotated[TenantContext, Depends(require_role(MembershipRole.MEMBER))]


async def accessible_project_ids(tenant: TenantContext, db: AsyncSession) -> list[uuid.UUID]:
    """Projects of the active organization the user can see: all of them for organization
    admins, superadmins and Project Managers, the ones with a project role otherwise.

    It is the permission filter of every search of the index (chunks with
    ``project_id`` null, organization content, are visible to any member).
    """
    repository = AccessRepository(db)
    if tenant.has_role(MembershipRole.MEMBER):
        return await repository.list_project_ids(tenant.organization_id)
    return await repository.list_member_project_ids(tenant.user.user_id, tenant.organization_id)


async def get_accessible_project_ids(tenant: CurrentTenant, db: DBSession) -> list[uuid.UUID]:
    return await accessible_project_ids(tenant, db)


AccessibleProjectIds = Annotated[list[uuid.UUID], Depends(get_accessible_project_ids)]


# PROJECT


@dataclass(frozen=True, slots=True)
class ProjectContext:
    """Who is acting (tenant), on which project and with which project role."""

    tenant: TenantContext
    project_id: uuid.UUID
    # None when an organization admin (or superadmin) is not a member of the project
    role: ProjectRole | None

    @property
    def is_organization_admin(self) -> bool:
        return self.tenant.has_role(MembershipRole.ADMIN)

    @property
    def sees_every_project(self) -> bool:
        """Project Managers (and above) see every project of the organization."""
        return self.tenant.has_role(MembershipRole.MEMBER)

    @property
    def effective_role(self) -> ProjectRole | None:
        """The role in the project, or viewer for a Project Manager that is not a member."""
        if self.role is None and self.sees_every_project:
            return ProjectRole.VIEWER
        return self.role

    def has_role(self, minimum: ProjectRole) -> bool:
        """An organization admin has every role in every project of the organization."""
        if self.is_organization_admin:
            return True
        role = self.effective_role
        return role is not None and role.at_least(minimum)


def project_not_found() -> HTTPException:
    # Also returned for projects of other organizations and for projects the user
    # cannot see (no enumeration)
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")


async def get_project_context(
    project_id: uuid.UUID, tenant: CurrentTenant, db: DBSession
) -> ProjectContext:
    repository = AccessRepository(db)
    if not await repository.project_exists(project_id, tenant.organization_id):
        raise project_not_found()
    role = await repository.get_project_role(
        project_id, tenant.user.user_id, tenant.organization_id
    )
    context = ProjectContext(
        tenant=tenant, project_id=project_id, role=capped_project_role(tenant.role, role)
    )
    if role is None and not context.sees_every_project:
        raise project_not_found()
    return context


def require_project_role(minimum: ProjectRole) -> Callable[..., Awaitable[ProjectContext]]:
    """Dependency factory: ``Depends(require_project_role(ProjectRole.ADMIN))``.
    An organization admin (or superadmin) always passes."""

    async def check_role(
        context: Annotated[ProjectContext, Depends(get_project_context)],
    ) -> ProjectContext:
        if not context.has_role(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires project role '{minimum}' or higher",
            )
        return context

    return check_role


ProjectViewer = Annotated[ProjectContext, Depends(get_project_context)]
ProjectContributor = Annotated[ProjectContext, Depends(require_project_role(ProjectRole.MEMBER))]
ProjectAdmin = Annotated[ProjectContext, Depends(require_project_role(ProjectRole.ADMIN))]
