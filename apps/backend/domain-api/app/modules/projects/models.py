import datetime
import uuid
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin, audit_user_column
from app.modules.memberships.models import MembershipRole

# Project key: uppercase letter followed by 1-9 uppercase letters or digits (ATH, WEB2...).
# Prefix of the task identifiers (ATH-1, ATH-2...), so it never changes after creation.
PROJECT_KEY_PATTERN = r"^[A-Z][A-Z0-9]{1,9}$"


class ProjectRole(StrEnum):
    """Role of a user inside one project.

    - admin: manages the project (settings and project members).
    - member: works on the project (will create and edit its tasks).
    - viewer: read-only access to the project.

    Admins of the organization (and superadmins) have full control over every
    project of the organization without needing a project role.
    """

    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"

    @property
    def level(self) -> int:
        return _ROLE_LEVELS[self]

    def at_least(self, minimum: "ProjectRole") -> bool:
        return self.level >= minimum.level


def capped_project_role(
    organization_role: MembershipRole | None, role: ProjectRole | None
) -> ProjectRole | None:
    """The project role a user really has: a ``contributor`` of the organization works on the
    projects it belongs to but never manages them, whatever role it was given in them."""
    if organization_role == MembershipRole.CONTRIBUTOR and role == ProjectRole.ADMIN:
        return ProjectRole.MEMBER
    return role


# Role hierarchy: higher value = more privileges
_ROLE_LEVELS: dict[ProjectRole, int] = {
    ProjectRole.VIEWER: 10,
    ProjectRole.MEMBER: 20,
    ProjectRole.ADMIN: 30,
}


class Project(OrganizationScopedMixin, Base):
    """A project of an organization. Its short ``key`` numbers its tasks (ATH-1, ATH-2...)."""

    __tablename__ = "projects"
    __table_args__ = (
        # Redundant with the PK, but required as target of the tenant-safe composite FKs
        # from project-scoped tables (project_members, and later tasks...)
        UniqueConstraint("project_id", "organization_id", name="uq_projects_project_organization"),
        # Keys are stored uppercase, so a plain unique constraint is case-insensitive
        UniqueConstraint("organization_id", "key", name="uq_projects_organization_key"),
        CheckConstraint(f"key ~ '{PROJECT_KEY_PATTERN}'", name="ck_projects_key_format"),
        CheckConstraint("task_counter >= 0", name="ck_projects_task_counter"),
        {"schema": "core"},
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    # organization_id comes from OrganizationScopedMixin
    # Immutable: task identifiers are built from it
    key: Mapped[str] = mapped_column(String(10), nullable=False)
    # Stored stripped. Unique per organization, case-insensitive (see uq_projects_organization_name)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(2000))
    # Last task number handed out (0 = no tasks yet). Incremented with an atomic
    # UPDATE ... RETURNING, so concurrent creations never get the same number.
    # Numbers are not reused after deleting a task (ATH-3 always means the same task).
    task_counter: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    # Audit: created_by is set on creation; updated_by on creation and on every
    # update that actually changes a value (mirrors created_at / updated_at)
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_projects_created_by")
    updated_by: Mapped[uuid.UUID | None] = audit_user_column("fk_projects_updated_by")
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
    "uq_projects_organization_name",
    Project.organization_id,
    func.lower(Project.name),
    unique=True,
)


class ProjectMember(OrganizationScopedMixin, Base):
    """A user taking part in a project with a given role.

    Both FKs are composite with organization_id, so the database guarantees that
    the project and the user's membership belong to the same organization:
    - deleting a project removes its members;
    - removing a user from the organization (membership) removes them from its projects.
    """

    __tablename__ = "project_members"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_project_members_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["user_id", "organization_id"],
            ["core.memberships.user_id", "core.memberships.organization_id"],
            name="fk_project_members_membership",
            ondelete="CASCADE",
        ),
        UniqueConstraint("project_id", "user_id", name="uq_project_members_project_user"),
        # Supports the cascade from memberships and "projects of a user" lookups
        Index("ix_core_project_members_user_organization", "user_id", "organization_id"),
        {"schema": "core"},
    )

    project_member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # organization_id comes from OrganizationScopedMixin
    # Stored as VARCHAR + CHECK (not a native PG enum) so adding roles is a trivial migration
    role: Mapped[ProjectRole] = mapped_column(
        Enum(
            ProjectRole,
            name="ck_project_members_role",
            native_enum=False,
            create_constraint=True,
            length=20,
            values_callable=lambda roles: [role.value for role in roles],
        ),
        nullable=False,
    )
    # Audit: who added the user to the project
    added_by: Mapped[uuid.UUID | None] = audit_user_column("fk_project_members_added_by")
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
