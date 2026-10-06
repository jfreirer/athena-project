from fastapi import APIRouter, Depends

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import CurrentUser, get_current_active_user
from app.modules.memberships.dependencies import CurrentTenant
from app.modules.memberships.schemas import MyOrganizationRead
from app.modules.memberships.service import MembershipService

from .schemas import OrganizationRead
from .service import OrganizationService

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
    # Every endpoint of this router requires an authenticated, active user
    dependencies=[Depends(get_current_active_user)],
)


@router.get("", response_model=list[MyOrganizationRead])
async def list_my_organizations(current_user: CurrentUser, db: DBSession):
    """Organizations the current user belongs to, with the user's role in each one."""
    return await MembershipService(db).list_my_organizations(current_user.user_id)


@router.get("/current", response_model=MyOrganizationRead)
async def get_current_organization(tenant: CurrentTenant, db: DBSession):
    """Active organization (``X-Organization-Id`` header) with the current user's role."""
    organization = await OrganizationService(db).get_by_id(tenant.organization_id)
    return MyOrganizationRead(
        **OrganizationRead.model_validate(organization).model_dump(),
        role=tenant.role,
    )
