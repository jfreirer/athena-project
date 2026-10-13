import datetime
import uuid

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin


def _audit_user_column(fk_name: str) -> Mapped[uuid.UUID | None]:
    """Audit column with the user who performed an action.

    Points to users (not memberships) so the record survives the author leaving
    the organization. RESTRICT: a user that appears as author cannot be deleted
    (disable it instead). Nullable only for rows created before auditing existed;
    the service always sets it.
    """
    return mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.users.user_id", name=fk_name, ondelete="RESTRICT"),
        index=True,
    )


class Team(OrganizationScopedMixin, Base):
    """A group of users of an organization, used for assignments to tasks or projects within the organization."""

    __tablename__ = "teams"
    __table_args__ = (
        # Redundant with the PK, but required as target of the tenant-safe composite FK
        # from team_members (a member can only point to a team of its own organization)
        UniqueConstraint("team_id", "organization_id", name="uq_teams_team_organization"),
        {"schema": "core"},
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    # organization_id comes from OrganizationScopedMixin
    # Stored stripped. Unique per organization, case-insensitive (see uq_teams_organization_name)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    # Audit: created_by is set on creation; updated_by on creation and on every
    # update that actually changes a value (mirrors created_at / updated_at)
    created_by: Mapped[uuid.UUID | None] = _audit_user_column("fk_teams_created_by")
    updated_by: Mapped[uuid.UUID | None] = _audit_user_column("fk_teams_updated_by")
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )


# Declared after the class: expression indexes need the mapped columns
Index(
    "uq_teams_organization_name",
    Team.organization_id,
    func.lower(Team.name),
    unique=True,
)


class TeamMember(OrganizationScopedMixin, Base):
    """A user belonging to a team. Plain membership: no role inside the team.

    Both FKs are composite with organization_id, so the database guarantees that
    the team and the user's membership belong to the same organization:
    - deleting a team removes its members;
    - removing a user from the organization (membership) removes them from its teams.
    """

    __tablename__ = "team_members"
    __table_args__ = (
        ForeignKeyConstraint(
            ["team_id", "organization_id"],
            ["core.teams.team_id", "core.teams.organization_id"],
            name="fk_team_members_team_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["user_id", "organization_id"],
            ["core.memberships.user_id", "core.memberships.organization_id"],
            name="fk_team_members_membership",
            ondelete="CASCADE",
        ),
        UniqueConstraint("team_id", "user_id", name="uq_team_members_team_user"),
        # Supports the cascade from memberships and "teams of a user" lookups
        Index("ix_core_team_members_user_organization", "user_id", "organization_id"),
        {"schema": "core"},
    )

    team_member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    team_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # organization_id comes from OrganizationScopedMixin
    # Audit: who added the user to the team
    added_by: Mapped[uuid.UUID | None] = _audit_user_column("fk_team_members_added_by")
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )
