"""Text of the core sources that is indexed: projects, work items (with their bug
details), comments and the history of each work item.

Only stable text goes in: title, descriptions, comments and, for bugs, how they were
resolved (in chunks of their own, so the symptoms and the solution do not dilute each
other). Status, assignee, priority or dates are read from core when answering, so the
vectors do not get stale. The exception is the history, a readable summary
regenerated whenever the work item gets new events.

Labels are in Spanish, like the content and the UI of the application.
"""

import datetime
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.external_tables import (
    bug_details,
    comments,
    projects,
    task_events,
    tasks,
    users,
)

from .embeddings import ChunkText, chunk_with_header
from .models import SourceType

TYPE_LABELS = {"epic": "épica", "task": "tarea", "bug": "bug", "subtask": "subtarea"}
# Same labels with their article ("la tarea", "el bug")
TYPE_WITH_ARTICLE = {
    "epic": "la épica",
    "task": "la tarea",
    "bug": "el bug",
    "subtask": "la subtarea",
}
FIELD_LABELS = {
    "title": "el título",
    "description": "la descripción",
    "status": "el estado",
    "priority": "la prioridad",
    "assignee": "el responsable",
    "due_date": "la fecha límite",
    "parent": "la tarea padre",
    "estimate": "la estimación",
    "severity": "la severidad",
    "steps_to_reproduce": "los pasos para reproducir",
    "environment": "el entorno",
    "affected_version": "la versión afectada",
    "resolution": "la resolución",
    "root_cause": "la causa raíz",
    "resolution_summary": "la solución aplicada",
    "fixed_in_version": "la versión corregida",
}
REASON_LABELS = {
    "status_deleted": "se eliminó su estado del flujo",
    "epic_deleted": "se eliminó su épica",
    "member_left": "el responsable dejó el proyecto",
}
RESOLUTION_LABELS = {
    "fixed": "corregido",
    "duplicate": "duplicado",
    "cannot_reproduce": "no se pudo reproducir",
    "wont_fix": "no se corregirá",
    "works_as_designed": "funciona como se diseñó",
}
# Most recent events rendered in the history of a work item
MAX_HISTORY_EVENTS = 200


@dataclass(frozen=True, slots=True)
class RenderedSource:
    """What gets indexed for one source: its chunks (empty: nothing to index) and the
    columns copied to them."""

    source_type: SourceType
    organization_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID | None
    comment_id: uuid.UUID | None
    # Title sent with the texts to the embedding model
    title: str
    chunks: list[ChunkText]


def task_key(project_key: str, number: int) -> str:
    return f"{project_key}-{number}"


# PROJECTS


async def render_project(db: AsyncSession, project_id: uuid.UUID) -> RenderedSource | None:
    row = (
        await db.execute(
            select(
                projects.c.organization_id,
                projects.c.key,
                projects.c.name,
                projects.c.description,
            ).where(projects.c.project_id == project_id)
        )
    ).one_or_none()
    if row is None:
        return None
    header = f"Proyecto {row.key} · {row.name}"
    return RenderedSource(
        source_type=SourceType.PROJECT,
        organization_id=row.organization_id,
        project_id=project_id,
        task_id=None,
        comment_id=None,
        title=row.name,
        chunks=chunk_with_header(header, row.description or "", {"key": row.key}),
    )


# WORK ITEMS


async def _task_row(db: AsyncSession, task_id: uuid.UUID):
    return (
        await db.execute(
            select(
                tasks.c.organization_id,
                tasks.c.project_id,
                tasks.c.number,
                tasks.c.type,
                tasks.c.title,
                tasks.c.description,
                projects.c.key.label("project_key"),
            )
            .join(projects, projects.c.project_id == tasks.c.project_id)
            .where(tasks.c.task_id == task_id)
        )
    ).one_or_none()


def task_body(
    description: str | None,
    *,
    steps_to_reproduce: str | None = None,
    environment: str | None = None,
    affected_version: str | None = None,
) -> str:
    """Indexed text of a work item below its header (shared with the drafts of the
    estimate suggestions, so drafts and indexed tasks are written alike)."""
    parts = [description or ""]
    if steps_to_reproduce:
        parts.append(f"Pasos para reproducir:\n{steps_to_reproduce}")
    details = [
        f"Entorno: {environment}" if environment else "",
        f"Versión afectada: {affected_version}" if affected_version else "",
    ]
    parts.append("\n".join(detail for detail in details if detail))
    return "\n\n".join(part for part in parts if part.strip())


def resolution_body(
    *,
    resolution: str | None,
    root_cause: str | None,
    resolution_summary: str | None,
    fixed_in_version: str | None,
) -> str:
    """How a bug was resolved (empty if it was not): what a new bug can learn from it."""
    lines = [
        f"Resolución: {RESOLUTION_LABELS.get(resolution, resolution)}" if resolution else "",
        f"Causa raíz:\n{root_cause}" if root_cause and root_cause.strip() else "",
        f"Solución aplicada:\n{resolution_summary}"
        if resolution_summary and resolution_summary.strip()
        else "",
        f"Versión corregida: {fixed_in_version}" if fixed_in_version else "",
    ]
    return "\n\n".join(line for line in lines if line)


def task_header(key: str | None, task_type: str, title: str) -> str:
    label = f"{TYPE_LABELS.get(task_type, task_type)} · {title}"
    return f"{key} · {label}" if key else label


async def render_task(db: AsyncSession, task_id: uuid.UUID) -> RenderedSource | None:
    row = await _task_row(db, task_id)
    if row is None:
        return None
    key = task_key(row.project_key, row.number)
    bug = None
    if row.type == "bug":
        bug = (
            await db.execute(
                select(
                    bug_details.c.steps_to_reproduce,
                    bug_details.c.environment,
                    bug_details.c.affected_version,
                    bug_details.c.resolution,
                    bug_details.c.root_cause,
                    bug_details.c.resolution_summary,
                    bug_details.c.fixed_in_version,
                ).where(bug_details.c.task_id == task_id)
            )
        ).one_or_none()
    body = task_body(
        row.description,
        steps_to_reproduce=bug.steps_to_reproduce if bug else None,
        environment=bug.environment if bug else None,
        affected_version=bug.affected_version if bug else None,
    )
    header = task_header(key, row.type, row.title)
    metadata = {"key": key, "number": row.number, "task_type": row.type}
    chunks = chunk_with_header(header, body, metadata)
    solution = (
        resolution_body(
            resolution=bug.resolution,
            root_cause=bug.root_cause,
            resolution_summary=bug.resolution_summary,
            fixed_in_version=bug.fixed_in_version,
        )
        if bug
        else ""
    )
    if solution:
        # Apart from the symptoms: a search by what failed finds the first chunks, one by
        # how it was fixed, these
        chunks += chunk_with_header(
            f"{header} · resolución", solution, {**metadata, "part": "resolution"}
        )
    return RenderedSource(
        source_type=SourceType.TASK,
        organization_id=row.organization_id,
        project_id=row.project_id,
        task_id=task_id,
        comment_id=None,
        title=f"{key} · {row.title}",
        chunks=chunks,
    )


# COMMENTS


async def render_comment(db: AsyncSession, comment_id: uuid.UUID) -> RenderedSource | None:
    row = (
        await db.execute(
            select(
                comments.c.organization_id,
                comments.c.project_id,
                comments.c.task_id,
                comments.c.body,
                users.c.full_name,
                users.c.email,
                projects.c.key.label("project_key"),
                projects.c.name.label("project_name"),
                tasks.c.number,
                tasks.c.title.label("task_title"),
            )
            .join(projects, projects.c.project_id == comments.c.project_id)
            .join(users, users.c.user_id == comments.c.author_id)
            .outerjoin(tasks, tasks.c.task_id == comments.c.task_id)
            .where(comments.c.comment_id == comment_id)
        )
    ).one_or_none()
    if row is None:
        return None
    author = row.full_name or row.email
    metadata: dict[str, Any] = {"author": author}
    if row.task_id is not None:
        key = task_key(row.project_key, row.number)
        metadata["key"] = key
        title = f"{key} · {row.task_title}"
        header = f"Comentario de {author} en {title}"
    else:
        title = row.project_name
        header = f"Comentario de {author} en el proyecto {row.project_key} · {row.project_name}"
    return RenderedSource(
        source_type=SourceType.COMMENT,
        organization_id=row.organization_id,
        project_id=row.project_id,
        task_id=row.task_id,
        comment_id=comment_id,
        title=title,
        chunks=chunk_with_header(header, row.body, metadata),
    )


# HISTORY


def _value(field: str, value: Any) -> str:
    if value is None or value == "":
        return "(vacío)"
    if isinstance(value, dict):
        if "name" in value:
            return str(value["name"])
        if "number" in value:
            return f"#{value['number']} {value.get('title', '')}".strip()
    if field == "estimate" and isinstance(value, int):
        hours, minutes = divmod(value, 60)
        return f"{hours}h {minutes}m" if minutes else f"{hours}h"
    return str(value)


def describe_event(kind: str, data: dict[str, Any]) -> str:
    if kind == "created":
        task_type = TYPE_WITH_ARTICLE.get(data.get("type", ""), "el elemento")
        return f"creó {task_type} «{data.get('title', '')}»"
    field = data.get("field", "")
    label = FIELD_LABELS.get(field, field)
    if "from" not in data and "to" not in data:
        text = f"editó {label}"
    else:
        text = (
            f"cambió {label} de «{_value(field, data.get('from'))}» "
            f"a «{_value(field, data.get('to'))}»"
        )
    reason = data.get("reason")
    if reason:
        text += f" ({REASON_LABELS.get(reason, reason)})"
    return text


async def render_task_history(db: AsyncSession, task_id: uuid.UUID) -> RenderedSource | None:
    row = await _task_row(db, task_id)
    if row is None:
        return None
    events = (
        await db.execute(
            select(
                task_events.c.kind,
                task_events.c.data,
                task_events.c.created_at,
                users.c.full_name,
                users.c.email,
            )
            .join(users, users.c.user_id == task_events.c.actor_id)
            .where(task_events.c.task_id == task_id)
            .order_by(task_events.c.created_at.desc(), task_events.c.event_id.desc())
            .limit(MAX_HISTORY_EVENTS)
        )
    ).all()
    key = task_key(row.project_key, row.number)
    lines = [
        f"{_date(event.created_at)} · {event.full_name or event.email} "
        f"{describe_event(event.kind, event.data)}"
        for event in reversed(events)
    ]
    return RenderedSource(
        source_type=SourceType.TASK_HISTORY,
        organization_id=row.organization_id,
        project_id=row.project_id,
        task_id=task_id,
        comment_id=None,
        title=f"{key} · {row.title}",
        chunks=(
            chunk_with_header(
                f"Historial de {key} · {row.title}",
                "\n".join(lines),
                {"key": key, "task_type": row.type},
            )
            if lines
            else []
        ),
    )


def _date(value: datetime.datetime) -> str:
    return value.astimezone(datetime.UTC).strftime("%Y-%m-%d")


RENDERERS = {
    SourceType.PROJECT: render_project,
    SourceType.TASK: render_task,
    SourceType.COMMENT: render_comment,
    SourceType.TASK_HISTORY: render_task_history,
}
