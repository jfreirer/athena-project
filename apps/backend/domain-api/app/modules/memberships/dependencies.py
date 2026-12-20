"""Authorization dependencies.

Access model:
- superadmin (``User.is_superadmin``): everything, in every organization, even
  without a membership. The only one who creates superadmin accounts and who can edit
  or remove them.
- admin (membership role): the same, but only inside the organizations it belongs to,
  and never over a superadmin account (creating, editing or removing it).
- member (membership role, shown as "Project Manager"): creates projects and manages the
  ones it creates (it becomes their project admin); sees every project of the organization
  (as a viewer where it has no role in it) and reads the rest of its organization.
- contributor (membership role, shown as "Miembro"): its own workspace only. It works on
  the projects it belongs to (creating tasks) but never manages them (its project role is
  capped at member), and it does not create projects nor read members, teams or the
  organization's documents.

rag-api replicates these rules (rag-api: app/modules/auth/dependencies.py):
any change here must be made there too.

Use these aliases in routers instead of checking roles by hand:
- ``CurrentTenant``: any member of the active organization (or a superadmin).
- ``AdminTenant``: admin of the active organization (or a superadmin).
- ``OrganizationReader``: who reads the organization itself (members, teams): the ``member``
  role ("Project Manager") and above. The ``contributor`` ("Miembro") only has its own
  workspace: the projects it belongs to and their tasks.
- ``ProjectCreator``: who may create projects (and plan them): the ``member`` role,
  shown as "Project Manager", and above. Deleting projects and managing the ones
  it did not create stay with the admin.
- ``SuperAdmin``: superadmin; not tied to an organization.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.organizations.service import OrganizationService
from app.modules.users.models import User

from .models import MembershipRole
from .service import MembershipService


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Who is acting (user), in which tenant (organization_id) and with which role."""

    user: User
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
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-Organization-Id header",
        )
    try:
        organization_id = uuid.UUID(x_organization_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-Organization-Id header",
        )

    membership = await MembershipService(db).get_membership(current_user.user_id, organization_id)
    if membership is not None:
        return TenantContext(user=current_user, organization_id=organization_id, role=membership.role)

    if current_user.is_superadmin:
        # A superadmin can already list every organization, so a 404 leaks nothing
        if await OrganizationService(db).get_by_id(organization_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )
        return TenantContext(user=current_user, organization_id=organization_id, role=None)

    # Same answer whether the organization exists or not (no tenant enumeration)
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not a member of this organization",
    )


CurrentTenant = Annotated[TenantContext, Depends(get_tenant_context)]


def require_role(minimum: MembershipRole) -> Callable[..., Awaitable[TenantContext]]:
    """Dependency factory: ``Depends(require_role(MembershipRole.ADMIN))``.

    A superadmin always passes.
    """

    async def check_role(tenant: CurrentTenant) -> TenantContext:
        if not tenant.has_role(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{minimum}' or higher",
            )
        return tenant

    return check_role


async def require_superadmin(current_user: CurrentUser) -> User:
    if not current_user.is_superadmin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Requires superadmin",
        )
    return current_user


AdminTenant = Annotated[TenantContext, Depends(require_role(MembershipRole.ADMIN))]
# Named apart from ``CurrentTenant`` so the permission to create projects can be tightened
# (a new, lower organization role) without touching the routers
ProjectCreator = Annotated[TenantContext, Depends(require_role(MembershipRole.MEMBER))]
OrganizationReader = Annotated[TenantContext, Depends(require_role(MembershipRole.MEMBER))]
SuperAdmin = Annotated[User, Depends(require_superadmin)]
