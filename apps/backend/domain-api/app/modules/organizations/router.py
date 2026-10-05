from fastapi import APIRouter, Depends

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import get_current_active_user

from .schemas import (
    OrganizationRead,
)
from .service import OrganizationService

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
    # Every endpoint of this router requires an authenticated, active user
    dependencies=[Depends(get_current_active_user)],
)


@router.get("", response_model=list[OrganizationRead])
async def get_organizations(db: DBSession):
    service = OrganizationService(db)
    return await service.get_all()
