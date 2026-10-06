import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.users.models import User

from .models import MembershipRole
from .service import MembershipService


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Who is acting (user), in which tenant (organization_id) and with which role."""

    user: User
    organization_id: uuid.UUID
    role: MembershipRole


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
    if membership is None:
        # Same answer whether the organization exists or not (no tenant enumeration)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this organization",
        )
    return TenantContext(user=current_user, organization_id=organization_id, role=membership.role)


CurrentTenant = Annotated[TenantContext, Depends(get_tenant_context)]


def require_role(minimum: MembershipRole) -> Callable[..., Awaitable[TenantContext]]:
    """Dependency factory: ``Depends(require_role(MembershipRole.ADMIN))``."""

    async def check_role(tenant: CurrentTenant) -> TenantContext:
        if not tenant.role.at_least(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role '{minimum}' or higher",
            )
        return tenant

    return check_role
