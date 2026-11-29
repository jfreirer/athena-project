"""Mentions of a work item: the tasks and comments whose indexed text names its key (ATH-12).
Read from the stored chunks: no embedding call and no language model."""

import re
import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.external_tables import projects, tasks
from app.modules.indexing.models import Chunk, SourceType

from .schemas import Mention

MENTIONS_LIMIT = 20
# Rows read before grouping them by task, so a very mentioned item stays cheap
CHUNKS_LIMIT = 500
EXCERPT_CHARS = 80
KEY_PATTERN = re.compile(r"[A-Z0-9]+-\d+")


def mention_pattern(key: str) -> str:
    # ATH-12 is not in ATH-123: the key must not be followed by another digit
    return rf"(^|[^A-Za-z0-9-]){key}([^0-9]|$)"


def excerpt_around(content: str, pattern: re.Pattern[str]) -> str:
    match = pattern.search(content)
    if match is None:
        return ""
    start = max(0, match.start() - EXCERPT_CHARS)
    end = min(len(content), match.end() + EXCERPT_CHARS)
    return " ".join(content[start:end].split())


async def mentions_of(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    task_id: uuid.UUID,
) -> list[Mention]:
    target = (
        await db.execute(
            select(projects.c.key, tasks.c.number)
            .join(projects, projects.c.project_id == tasks.c.project_id)
            .where(
                tasks.c.task_id == task_id,
                tasks.c.organization_id == organization_id,
                tasks.c.project_id.in_(visible_project_ids),
            )
        )
    ).first()
    if target is None:
        return []
    key = f"{target.key}-{target.number}"
    if not KEY_PATTERN.fullmatch(key):
        return []

    pattern = mention_pattern(key)
    compiled = re.compile(pattern)
    rows = (
        await db.execute(
            select(
                Chunk.content,
                tasks.c.task_id,
                tasks.c.number,
                tasks.c.title,
                tasks.c.project_id,
                projects.c.key,
                projects.c.name,
            )
            .join(tasks, tasks.c.task_id == Chunk.task_id)
            .join(projects, projects.c.project_id == tasks.c.project_id)
            .where(
                Chunk.organization_id == organization_id,
                Chunk.source_type.in_([SourceType.TASK, SourceType.COMMENT]),
                Chunk.project_id.in_(visible_project_ids),
                Chunk.task_id != task_id,
                Chunk.content.contains(key),
                Chunk.content.op("~")(pattern),
            )
            .order_by(tasks.c.updated_at.desc())
            .limit(CHUNKS_LIMIT)
        )
    ).all()

    mentions: dict[uuid.UUID, Mention] = {}
    for row in rows:
        if row.task_id in mentions or len(mentions) >= MENTIONS_LIMIT:
            continue
        mentions[row.task_id] = Mention(
            task_id=row.task_id,
            key=f"{row.key}-{row.number}",
            title=row.title,
            project_id=row.project_id,
            project_key=row.key,
            project_name=row.name,
            excerpt=excerpt_around(row.content, compiled),
        )
    return list(mentions.values())
