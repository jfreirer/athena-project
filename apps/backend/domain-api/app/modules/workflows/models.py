import datetime
import uuid
from enum import StrEnum

from sqlalchemy import (
    Boolean,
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
from app.core.models import OrganizationScopedMixin


class StatusCategory(StrEnum):
    """What a status means, whatever its name. The rest of the app relies on it:

    - todo: not started.
    - in_progress: being worked on (in progress, in review, blocked...).
    - done: finished. Counts as done in the progress of epics and tasks, and a
      done task is never overdue.
    """

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


def _category_enum() -> Enum:
    # Stored as VARCHAR + CHECK (not a native PG enum) so adding values is a trivial migration
    return Enum(
        StatusCategory,
        name="ck_workflow_statuses_category",
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda values: [value.value for value in values],
    )


class WorkflowStatus(OrganizationScopedMixin, Base):
    """A status of the workflow of a project (each project has its own statuses).

    Exactly one status per project is the initial one (new tasks start there):
    the partial unique index guarantees "at most one", the service "at least one".
    A status cannot be deleted while tasks use it (FK from tasks).
    """

    __tablename__ = "workflow_statuses"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_workflow_statuses_project_organization",
            ondelete="CASCADE",
        ),
        # Target of the composite FKs from tasks and transitions (same project)
        UniqueConstraint("status_id", "project_id", name="uq_workflow_statuses_status_project"),
        CheckConstraint("position >= 0", name="ck_workflow_statuses_position"),
        Index(
            "uq_workflow_statuses_project_initial",
            "project_id",
            unique=True,
            postgresql_where=text("is_initial"),
        ),
        Index("ix_core_workflow_statuses_project_position", "project_id", "position"),
        {"schema": "core"},
    )

    status_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Stored stripped. Unique per project, case-insensitive (see uq_workflow_statuses_project_name)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    category: Mapped[StatusCategory] = mapped_column(_category_enum(), nullable=False)
    # Order of the board columns and of the status lists (ties: creation order)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_initial: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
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
    "uq_workflow_statuses_project_name",
    WorkflowStatus.project_id,
    func.lower(WorkflowStatus.name),
    unique=True,
)


class WorkflowTransition(OrganizationScopedMixin, Base):
    """An allowed status change in a project: a task in ``from`` can move to ``to``.

    Both statuses belong to the same project (composite FKs). Deleting a status
    removes its transitions.
    """

    __tablename__ = "workflow_transitions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_workflow_transitions_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["from_status_id", "project_id"],
            ["core.workflow_statuses.status_id", "core.workflow_statuses.project_id"],
            name="fk_workflow_transitions_from_status",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["to_status_id", "project_id"],
            ["core.workflow_statuses.status_id", "core.workflow_statuses.project_id"],
            name="fk_workflow_transitions_to_status",
            ondelete="CASCADE",
        ),
        UniqueConstraint("from_status_id", "to_status_id", name="uq_workflow_transitions_from_to"),
        CheckConstraint("from_status_id <> to_status_id", name="ck_workflow_transitions_not_same"),
        # Supports the cascade when deleting the target status
        Index("ix_core_workflow_transitions_to_status_id", "to_status_id"),
        Index("ix_core_workflow_transitions_project_id", "project_id"),
        {"schema": "core"},
    )

    transition_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    from_status_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    to_status_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


# Workflow of every new project (and of the projects that existed before workflows).
# Every status can move to every other one: admins restrict it afterwards.
DEFAULT_STATUSES: list[tuple[str, StatusCategory]] = [
    ("Por hacer", StatusCategory.TODO),
    ("En curso", StatusCategory.IN_PROGRESS),
    ("En revisión", StatusCategory.IN_PROGRESS),
    ("Hecho", StatusCategory.DONE),
]
