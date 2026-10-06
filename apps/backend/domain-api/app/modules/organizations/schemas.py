import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class OrganizationRead(BaseModel):
    """Schema for reading an organization."""

    model_config = ConfigDict(from_attributes=True)

    organization_id: uuid.UUID
    name: str
    domain: str | None
    created_at: datetime.datetime | None
    updated_at: datetime.datetime | None


class OrganizationCreate(BaseModel):
    """Schema for creating a new organization."""

    name: str = Field(min_length=1, max_length=255)
    domain: str | None = Field(default=None, max_length=255)
