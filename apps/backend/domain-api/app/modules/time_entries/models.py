import datetime
import uuid

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin, audit_user_column

# Longest single entry: a day. Longer periods are logged as several entries
MAX_ENTRY_MINUTES = 24 * 60


class TimeEntry(OrganizationScopedMixin, Base):
    """Time spent by a user on a task, bug or subtask on a given day.

    Epics take no entries: they add up the time of their tasks and bugs. The FK
    includes the task type with a column that can never be 'epic', so the database
    rejects entries on epics. Deleting the task (or its project) deletes its entries.

    ``user_id`` points to the user (not to the project membership): the entries are
    kept, as history, when the user leaves the project or the organization.
    """

    __tablename__ = "time_entries"
    __table_args__ = (
        # Same project as the task
        ForeignKeyConstraint(
            ["task_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name="fk_time_entries_task_project",
            ondelete="CASCADE",
        ),
        # Never an epic (and same organization as the task)
        ForeignKeyConstraint(
            ["task_id", "task_type", "organization_id"],
            ["core.tasks.task_id", "core.tasks.type", "core.tasks.organization_id"],
            name="fk_time_entries_task_type",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["user_id"],
            ["core.users.user_id"],
            name="fk_time_entries_user",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "task_type IN ('task', 'bug', 'subtask')", name="ck_time_entries_task_type"
        ),
        CheckConstraint(
            f"minutes > 0 AND minutes <= {MAX_ENTRY_MINUTES}", name="ck_time_entries_minutes"
        ),
        # Entries of a task (and of its subtasks, through the task)
        Index("ix_core_time_entries_task_id", "task_id"),
        # Project report, by date
        Index("ix_core_time_entries_project_date", "project_id", "work_date"),
        Index("ix_core_time_entries_user_id", "user_id"),
        {"schema": "core"},
    )

    time_entry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Copy of the task's type (immutable), part of the FK that rules out epics
    task_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # Who did the work (always the user who logs it)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Day the work was done (not in the future: checked by the API)
    work_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(String(500))
    # Audit: who created the entry
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_time_entries_created_by")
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
