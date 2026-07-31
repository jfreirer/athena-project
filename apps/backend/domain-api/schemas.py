import datetime
import uuid

from pydantic import BaseModel, ConfigDict


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    domain: str | None
    created_at: datetime.datetime | None
    updated_at: datetime.datetime | None
