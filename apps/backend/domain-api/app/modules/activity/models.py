import datetime
import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy import Enum, ForeignKeyConstraint, Index, text
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin


class TaskEventKind(StrEnum):
    """What happened to a work item.

    - created: it was created. ``data``: {"type", "title"}.
    - field_changed: a field changed. ``data``: {"field", "from", "to", "reason"?}.
    - bug_changed: a bug detail changed. ``data``: {"field", "from", "to"}.

    Values are snapshots taken when it happened (e.g. the name of the status, of the
    assignee), so the history still reads right after renames or deletions. Long
    texts (description, steps to reproduce) store no values, only that they changed.
    """

    CREATED = "created"
    FIELD_CHANGED = "field_changed"
    BUG_CHANGED = "bug_changed"


class TaskEventReason(StrEnum):
    """Why a change happened when it was not a direct edit of the item."""

    STATUS_DELETED = "status_deleted"  # its status was removed from the workflow
    EPIC_DELETED = "epic_deleted"  # its epic was deleted
    MEMBER_LEFT = "member_left"  # its assignee left the project or the organization


class TaskEvent(OrganizationScopedMixin, Base):
    """An entry of the history of a work item. Append-only: never edited or deleted
    (except with its task, which deletes its history)."""

    __tablename__ = "task_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["task_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name="fk_task_events_task_project",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["actor_id"], ["core.users.user_id"], name="fk_task_events_actor", ondelete="RESTRICT"
        ),
        # History of a task, newest first
        Index("ix_core_task_events_task_created", "task_id", "created_at"),
        Index("ix_core_task_events_project_id", "project_id"),
        Index("ix_core_task_events_actor_id", "actor_id"),
        {"schema": "core"},
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Who did it
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    kind: Mapped[TaskEventKind] = mapped_column(
        Enum(
            TaskEventKind,
            name="ck_task_events_kind",
            native_enum=False,
            create_constraint=True,
            length=20,
            values_callable=lambda values: [value.value for value in values],
        ),
        nullable=False,
    )
    data: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
