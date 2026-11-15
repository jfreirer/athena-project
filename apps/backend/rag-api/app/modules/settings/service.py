import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import runtime_settings, secrets
from app.core.external_tables import users

from .models import AppSetting
from .schemas import GoogleKeyRead, SettingsRead, SettingsUpdate

HINT_LENGTH = 4


def _hint(key: str | None) -> str | None:
    return f"…{key[-HINT_LENGTH:]}" if key and len(key) > HINT_LENGTH * 2 else None


class SettingsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self) -> SettingsRead:
        snapshot = await runtime_settings.load(self.db)
        row = (await self.db.execute(select(AppSetting))).scalar_one_or_none()
        updated_by = None
        if row is not None and row.updated_by is not None:
            person = (
                await self.db.execute(
                    select(users.c.full_name, users.c.email).where(
                        users.c.user_id == row.updated_by
                    )
                )
            ).one_or_none()
            updated_by = (person.full_name or person.email) if person else None
        key = snapshot.google_api_key
        return SettingsRead(
            google_api_key=GoogleKeyRead(
                configured=key is not None,
                source=snapshot.key_source,
                hint=_hint(key.get_secret_value()) if key is not None else None,
            ),
            auto_indexing=snapshot.auto_indexing,
            updated_at=row.updated_at if row else None,
            updated_by=updated_by,
        )

    async def update(self, data: SettingsUpdate, user_id: uuid.UUID) -> SettingsRead:
        fields = data.model_fields_set
        values: dict = {"updated_by": user_id}
        if "google_api_key" in fields:
            values["google_api_key_encrypted"] = (
                secrets.encrypt(data.google_api_key) if data.google_api_key else None
            )
        if "auto_indexing" in fields and data.auto_indexing is not None:
            values["auto_indexing"] = data.auto_indexing

        # Creates the only row on first use
        await self.db.execute(
            insert(AppSetting)
            .values(singleton=True, **values)
            .on_conflict_do_update(index_elements=["singleton"], set_={**values, "updated_at": func.now()})
        )
        await self.db.commit()
        # This process uses the new values at once; the others within seconds
        await runtime_settings.refresh(self.db, force=True)
        return await self.get()

