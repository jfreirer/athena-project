import datetime
import uuid

from pydantic import BaseModel, ConfigDict

from app.modules.organizations.schemas import OrganizationRead

from .models import MembershipRole


class MembershipRead(BaseModel):
    """Schema for reading a membership."""
    model_config = ConfigDict(from_attributes=True)

    membership_id: uuid.UUID
    user_id: uuid.UUID
    organization_id: uuid.UUID
    role: MembershipRole
    created_at: datetime.datetime
    updated_at: datetime.datetime


class MyOrganizationRead(OrganizationRead):
    """An organization as seen by the current user: includes the user's role in it."""

    role: MembershipRole
