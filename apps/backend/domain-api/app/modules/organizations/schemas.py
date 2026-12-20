import datetime
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

OrganizationName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
# A blank description is stored as NULL
OrganizationDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=255),
    AfterValidator(lambda value: value or None),
]


class OrganizationRead(BaseModel):
    """Schema for reading an organization."""

    model_config = ConfigDict(from_attributes=True)

    organization_id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class OrganizationCreate(BaseModel):
    """Schema for creating a new organization (superadmin only)."""

    name: OrganizationName
    description: OrganizationDescription | None = None


class OrganizationUpdate(BaseModel):
    """Partial update: only the fields sent are changed. ``description: null`` clears it."""

    name: OrganizationName | None = None
    description: OrganizationDescription | None = None

    @field_validator("name")
    @classmethod
    def name_not_null(cls, value: str | None) -> str:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("name cannot be null")
        return value
