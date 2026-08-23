from app.core.dependencies import get_db
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from .schemas import (
    OrganizationRead,
)
from .service import OrganizationService

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
)


@router.get("", response_model=list[OrganizationRead],)
async def get_organizations(db: AsyncSession = Depends(get_db),):
    service = OrganizationService(db)
    return await service.get_all()
