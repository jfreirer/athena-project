import datetime
import uuid
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

from app.modules.memberships.schemas import MemberTeamRead

from .models import ProjectRole

# Accepted in any casing and stored uppercase (" ath " -> "ATH"). Same rule as
# ck_projects_key_format: a letter followed by 1-9 letters or digits
ProjectKey = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        pattern=r"^[A-Za-z][A-Za-z0-9]{1,9}$",
    ),
]
ProjectName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# A blank description is stored as NULL
ProjectDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=2000),
    AfterValidator(lambda value: value or None),
]


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    project_id: uuid.UUID
    organization_id: uuid.UUID
    key: str
    name: str
    description: str | None
    # Audit: user_id of the author. null = unknown
    created_by: uuid.UUID | None
    updated_by: uuid.UUID | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class MyProjectRead(ProjectRead):
    """A project as seen by the current user: includes the user's role in it.

    ``role`` is null when an organization admin (or superadmin) sees a project
    it is not a member of.
    """

    role: ProjectRole | None


class ProjectSort(StrEnum):
    """Fields the project listing can be sorted by."""

    NAME = "name"
    KEY = "key"
    MEMBER_COUNT = "member_count"
    CREATED_AT = "created_at"


class ProjectSummaryRead(MyProjectRead):
    """A project in a listing, with its number of members."""

    member_count: int


class ProjectCreate(BaseModel):
    """Schema for creating a project in the active organization."""

    key: ProjectKey
    name: ProjectName
    description: ProjectDescription | None = None


class ProjectUpdate(BaseModel):
    """Partial update: only the fields sent are changed. ``description: null`` clears it.

    The key cannot be changed: task identifiers are built from it.
    """

    name: ProjectName | None = None
    description: ProjectDescription | None = None

    @field_validator("name")
    @classmethod
    def name_not_null(cls, value: str | None) -> str:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("name cannot be null")
        return value


class ProjectMemberRead(BaseModel):
    """A project member with the user's public data."""

    user_id: uuid.UUID
    email: str
    full_name: str | None
    role: ProjectRole
    added_at: datetime.datetime
    # Audit: user_id of who added the member. null = unknown
    added_by: uuid.UUID | None


class ProjectMemberDetail(ProjectMemberRead):
    """A project member with the teams of the organization it belongs to."""

    teams: list[MemberTeamRead]


class ProjectMemberAdd(BaseModel):
    """Schema for adding a member to a project. The user must belong to the organization."""

    user_id: uuid.UUID
    role: ProjectRole = ProjectRole.MEMBER


class ProjectMemberRoleUpdate(BaseModel):
    role: ProjectRole
