"""Records the history of the work items (``TaskEvent``).

Called by the services that change tasks, in the same transaction as the change,
so a change is never saved without its event (or the other way round).
"""

import datetime
import uuid
from collections.abc import Iterable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.models import BugDetails, Task
from app.modules.tasks.repository import TaskRepository
from app.modules.users.models import User
from app.modules.workflows.models import WorkflowStatus

from .models import TaskEvent, TaskEventKind, TaskEventReason

# Task column -> field name in the history
TRACKED_FIELDS = {
    "title": "title",
    "description": "description",
    "status_id": "status",
    "priority": "priority",
    "assignee_id": "assignee",
    "due_date": "due_date",
    "parent_id": "parent",
    "estimate_minutes": "estimate",
}
TRACKED_BUG_FIELDS = (
    "severity",
    "steps_to_reproduce",
    "environment",
    "affected_version",
    "resolution",
    "root_cause",
    "resolution_summary",
    "fixed_in_version",
)
# Long texts: only "it changed", without the values
VALUELESS_FIELDS = {"description", "steps_to_reproduce", "root_cause", "resolution_summary"}


class ActivityRecorder:
    """Adds history events to the session (the caller's transaction commits them)."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._cache: dict[tuple[str, Any], Any] = {}

    async def _snapshot(self, field: str, value: Any) -> Any:
        """A value as it reads now (names, not ids), for the history."""
        if value is None:
            return None
        key = (field, value)
        if key in self._cache:
            return self._cache[key]

        snapshot: Any
        if field == "status":
            status = await self.db.get(WorkflowStatus, value)
            snapshot = status and {
                "status_id": str(status.status_id),
                "name": status.name,
                "category": status.category.value,
            }
        elif field == "assignee":
            user = await self.db.get(User, value)
            snapshot = user and {
                "user_id": str(user.user_id),
                "name": user.full_name or user.email,
            }
        elif field == "parent":
            parent = await self.db.get(Task, value)
            snapshot = parent and {
                "number": parent.number,
                "title": parent.title,
                "type": parent.type.value,
            }
        elif isinstance(value, datetime.date):
            snapshot = value.isoformat()
        elif hasattr(value, "value"):  # enums
            snapshot = value.value
        else:
            snapshot = value
        self._cache[key] = snapshot
        return snapshot

    def _add(self, task: Task, actor_id: uuid.UUID, kind: TaskEventKind, data: dict) -> None:
        self.db.add(
            TaskEvent(
                organization_id=task.organization_id,
                project_id=task.project_id,
                task_id=task.task_id,
                actor_id=actor_id,
                kind=kind,
                data=data,
            )
        )

    async def _change(
        self, field: str, old: Any, new: Any, reason: TaskEventReason | None
    ) -> dict:
        data: dict[str, Any] = {"field": field}
        if field not in VALUELESS_FIELDS:
            data["from"] = await self._snapshot(field, old)
            data["to"] = await self._snapshot(field, new)
        if reason is not None:
            data["reason"] = reason.value
        return data

    async def created(self, task: Task, actor_id: uuid.UUID) -> None:
        self._add(
            task, actor_id, TaskEventKind.CREATED, {"type": task.type.value, "title": task.title}
        )

    async def task_changed(
        self,
        task: Task,
        changes: dict[str, Any],
        actor_id: uuid.UUID,
        *,
        reason: TaskEventReason | None = None,
    ) -> None:
        """One event per tracked column of ``changes`` (column -> new value). Call it
        before applying the changes: the old values are read from ``task``."""
        for column, new in changes.items():
            field = TRACKED_FIELDS.get(column)
            if field is None:
                continue
            data = await self._change(field, getattr(task, column), new, reason)
            self._add(task, actor_id, TaskEventKind.FIELD_CHANGED, data)

    async def bug_changed(
        self, task: Task, bug: BugDetails, changes: dict[str, Any], actor_id: uuid.UUID
    ) -> None:
        """Like ``task_changed``, for the details of a bug (call it before applying them)."""
        for field, new in changes.items():
            if field not in TRACKED_BUG_FIELDS:
                continue
            data = await self._change(field, getattr(bug, field), new, None)
            self._add(task, actor_id, TaskEventKind.BUG_CHANGED, data)

    async def tasks_changed(
        self,
        tasks: Iterable[Task],
        column: str,
        new: Any,
        actor_id: uuid.UUID,
        reason: TaskEventReason,
    ) -> None:
        """The same change on many tasks, done in bulk elsewhere (e.g. moving the tasks
        of a deleted status). Call it before the bulk change."""
        for task in tasks:
            if getattr(task, column) != new:
                await self.task_changed(task, {column: new}, actor_id, reason=reason)


async def record_unassignment(
    db: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    actor_id: uuid.UUID,
    project_id: uuid.UUID | None = None,
) -> None:
    """Adds to the history of the tasks of ``user_id`` that it is unassigned because it
    leaves the project (or, without ``project_id``, the organization). The database
    unassigns them afterwards (FK ON DELETE SET NULL)."""
    tasks = await TaskRepository(db).list_assigned(organization_id, user_id, project_id)
    await ActivityRecorder(db).tasks_changed(
        tasks, "assignee_id", None, actor_id, TaskEventReason.MEMBER_LEFT
    )


async def record_status_moves(
    db: AsyncSession,
    project_id: uuid.UUID,
    from_status_id: uuid.UUID,
    to_status_id: uuid.UUID,
    actor_id: uuid.UUID,
) -> None:
    """Adds to the history of the tasks of a deleted status that they move to another
    one (call it before moving them)."""
    tasks = await TaskRepository(db).list_in_status(project_id, from_status_id)
    await ActivityRecorder(db).tasks_changed(
        tasks, "status_id", to_status_id, actor_id, TaskEventReason.STATUS_DELETED
    )
