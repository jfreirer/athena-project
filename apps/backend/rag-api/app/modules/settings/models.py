"""General settings of the application, set by the platform superadmin."""

import datetime
import uuid

from sqlalchemy import Boolean, CheckConstraint, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import RAG_SCHEMA, audit_user_column, updated_at_column


class AppSetting(Base):
    """The only row of the table (``singleton`` is always true): application-wide settings.

    ``google_api_key_encrypted`` is the Google API key used to embed and to ask the models,
    encrypted (``app.core.secrets``). Null: the ``GOOGLE_API_KEY`` environment variable is used.
    ``auto_indexing``: whether new and changed content is indexed without asking for it.
    """

    __tablename__ = "app_settings"
    __table_args__ = (
        CheckConstraint("singleton", name="ck_app_settings_singleton"),
        {"schema": RAG_SCHEMA},
    )

    singleton: Mapped[bool] = mapped_column(
        Boolean, primary_key=True, server_default=text("true")
    )
    google_api_key_encrypted: Mapped[str | None] = mapped_column(Text)
    auto_indexing: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    updated_by: Mapped[uuid.UUID | None] = audit_user_column("fk_app_settings_updated_by")
    updated_at: Mapped[datetime.datetime] = updated_at_column()
