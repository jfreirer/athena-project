import datetime
import uuid
from enum import StrEnum

from sqlalchemy import Enum, ForeignKey, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin


class MembershipRole(StrEnum):
    """Role of a user inside one organization.

    - admin: full control over the organization (settings, members, teams, every project).
    - contributor: shown as "Miembro". The lowest role: the user's own workspace (home and
      the projects it belongs to) and creating tasks there. It cannot create projects, manage
      the people or the workflow of a project (its project role is capped at ``member``), or
      read the organization (members, teams, documents).
    - member: shown as "Project Manager". Creates projects (and becomes the admin of the
      ones it creates) and reads the rest of the organization; it does not manage members
      or teams. It sees every project, as a viewer where it has no role in it. The stored value stays ``member``.

    Platform-wide control is not a membership role: see ``User.is_superadmin``.
    """

    ADMIN = "admin"
    MEMBER = "member"
    CONTRIBUTOR = "contributor"

    @property
    def level(self) -> int:
        return _ROLE_LEVELS[self]

    def at_least(self, minimum: "MembershipRole") -> bool:
        return self.level >= minimum.level


# Role hierarchy: higher value = more privileges
_ROLE_LEVELS: dict[MembershipRole, int] = {
    MembershipRole.CONTRIBUTOR: 5,
    MembershipRole.MEMBER: 10,
    MembershipRole.ADMIN: 20,
}


class Membership(OrganizationScopedMixin, Base):
    """A user belonging to an organization with a given role."""

    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "organization_id", name="uq_memberships_user_organization"),
        {"schema": "core"},
    )

    membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    # organization_id comes from OrganizationScopedMixin
    # Stored as VARCHAR + CHECK (not a native PG enum) so adding roles is a trivial migration
    role: Mapped[MembershipRole] = mapped_column(
        Enum(
            MembershipRole,
            name="ck_memberships_role",
            native_enum=False,
            create_constraint=True,
            length=20,
            values_callable=lambda roles: [role.value for role in roles],
        ),
        nullable=False,
    )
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
