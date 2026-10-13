import datetime
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

OrganizationName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
# Stored lowercase; a blank domain is stored as NULL
OrganizationDomain = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=255),
    AfterValidator(lambda value: value or None),
]


class OrganizationRead(BaseModel):
    """Schema for reading an organization."""

    model_config = ConfigDict(from_attributes=True)

    organization_id: uuid.UUID
    name: str
    domain: str | None
    created_at: datetime.datetime | None
    updated_at: datetime.datetime | None


class OrganizationCreate(BaseModel):
    """Schema for creating a new organization (superadmin only)."""

    name: OrganizationName
    domain: OrganizationDomain | None = None


class OrganizationUpdate(BaseModel):
    """Partial update: only the fields sent are changed. ``domain: null`` clears it."""

    name: OrganizationName | None = None
    domain: OrganizationDomain | None = None

    @field_validator("name")
    @classmethod
    def name_not_null(cls, value: str | None) -> str:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("name cannot be null")
        return value
