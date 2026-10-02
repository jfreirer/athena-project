from app.core.dependencies import get_db, get_current_user
from fastapi import APIRouter, Depends
from app.modules.users.schemas import User

from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated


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

@router.get("/secure", response_model=list[OrganizationRead],)
async def get_organizationsSecure(current_user: Annotated[User, Depends(get_current_user)], db: AsyncSession = Depends(get_db),):
    return current_user
