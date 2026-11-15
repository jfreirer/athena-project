"""General settings of the application. Platform superadmin only."""

from fastapi import APIRouter

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import SuperadminUser

from .schemas import SettingsRead, SettingsUpdate
from .service import SettingsService

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=SettingsRead)
async def get_settings(user: SuperadminUser, db: DBSession):
    return await SettingsService(db).get()


@router.put("", response_model=SettingsRead)
async def update_settings(data: SettingsUpdate, user: SuperadminUser, db: DBSession):
    """Saves the settings sent (the ones left out stay as they are)."""
    return await SettingsService(db).update(data, user.user_id)
