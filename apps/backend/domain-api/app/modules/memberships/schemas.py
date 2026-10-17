import datetime
import uuid
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr, Field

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
    """An organization as seen by the current user: includes the user's role in it.

    ``role`` is null when a superadmin sees an organization it does not belong to.
    """

    role: MembershipRole | None


class OrganizationAdminRead(MyOrganizationRead):
    """An organization in the platform administration listing (superadmin)."""

    member_count: int


class OrganizationMemberRead(BaseModel):
    """A member of the active organization with the user's public data."""

    user_id: uuid.UUID
    email: str
    full_name: str | None
    disabled: bool
    role: MembershipRole
    joined_at: datetime.datetime


class MemberTeamRead(BaseModel):
    """A team the member belongs to."""

    team_id: uuid.UUID
    name: str
    description: str | None
    # When the member was added to the team
    added_at: datetime.datetime


class OrganizationMemberDetail(OrganizationMemberRead):
    """A member of the active organization with the teams it belongs to (by name)."""

    teams: list[MemberTeamRead]


class MemberSort(StrEnum):
    """Fields the member listing can be sorted by."""

    NAME = "name"  # full name, or the email when there is none
    EMAIL = "email"
    ROLE = "role"
    JOINED_AT = "joined_at"


class OrganizationSort(StrEnum):
    """Fields the platform listing of organizations can be sorted by."""

    NAME = "name"
    DOMAIN = "domain"
    MEMBER_COUNT = "member_count"
    CREATED_AT = "created_at"


class MemberStats(BaseModel):
    """KPIs over every member of the active organization (not just one page)."""

    total: int
    admins: int
    members: int
    active: int
    disabled: int
    # Joined the organization in the last ``recent_days`` days
    recent: int
    recent_days: int


class MemberAdd(BaseModel):
    """Add a user to the active organization.

    If the email belongs to an existing user, that user is added and
    ``full_name``/``password`` are ignored (an organization admin never changes
    the account of an existing user). Otherwise ``password`` is required and the
    user is created.
    """

    email: EmailStr = Field(max_length=255)
    role: MembershipRole = MembershipRole.MEMBER
    full_name: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class MemberRoleUpdate(BaseModel):
    role: MembershipRole
