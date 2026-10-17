import datetime
import uuid
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

TeamName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# A blank description is stored as NULL
TeamDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=500),
    AfterValidator(lambda value: value or None),
]


class TeamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    team_id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: str | None
    # Audit: user_id of the author. null = unknown (rows created before auditing)
    created_by: uuid.UUID | None
    updated_by: uuid.UUID | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class TeamSort(StrEnum):
    """Fields the team listing can be sorted by."""

    NAME = "name"
    MEMBER_COUNT = "member_count"
    CREATED_AT = "created_at"


class TeamSummaryRead(TeamRead):
    """A team in a listing, with its number of members."""

    member_count: int


class TeamStats(BaseModel):
    """KPIs of the teams of the active organization."""

    teams: int
    # Teams without members
    empty_teams: int
    # Members of the largest team (0 without teams)
    largest_team: int
    # Average members per team (0 without teams)
    average_team_size: float
    # Members of the organization, split by whether they belong to some team
    members_total: int
    members_with_team: int
    members_without_team: int


class TeamCreate(BaseModel):
    """Schema for creating a team in the active organization."""

    name: TeamName
    description: TeamDescription | None = None


class TeamUpdate(BaseModel):
    """Partial update: only the fields sent are changed. ``description: null`` clears it."""

    name: TeamName | None = None
    description: TeamDescription | None = None

    @field_validator("name")
    @classmethod
    def name_not_null(cls, value: str | None) -> str:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("name cannot be null")
        return value


class TeamMemberRead(BaseModel):
    """A team member with the user's public data."""

    user_id: uuid.UUID
    email: str
    full_name: str | None
    added_at: datetime.datetime
    # Audit: user_id of who added the member. null = unknown (rows created before auditing)
    added_by: uuid.UUID | None


class TeamMemberAdd(BaseModel):
    """Schema for adding a member to a team. The user must belong to the organization."""

    user_id: uuid.UUID
