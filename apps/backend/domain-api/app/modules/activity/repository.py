import uuid
from collections.abc import Sequence

from sqlalchemy import Row, func, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.models import Comment
from app.modules.users.models import User

from .models import TaskEvent
from .schemas import ActivityFilter


class ActivityRepository:
    """The timeline of a work item: its comments and its history. Never commits."""

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _sources(task_id: uuid.UUID, only: ActivityFilter):
        """(source, id, created_at) of the comments and/or events of the task."""
        sources = []
        if only != ActivityFilter.HISTORY:
            sources.append(
                select(
                    literal("comment").label("source"),
                    Comment.comment_id.label("id"),
                    Comment.created_at.label("created_at"),
                ).where(Comment.task_id == task_id)
            )
        if only != ActivityFilter.COMMENTS:
            sources.append(
                select(
                    literal("event").label("source"),
                    TaskEvent.event_id.label("id"),
                    TaskEvent.created_at.label("created_at"),
                ).where(TaskEvent.task_id == task_id)
            )
        return union_all(*sources).subquery() if len(sources) > 1 else sources[0].subquery()

    async def page(
        self, task_id: uuid.UUID, only: ActivityFilter, *, limit: int, offset: int
    ) -> Sequence[Row[tuple[str, uuid.UUID]]]:
        """One page of the timeline, newest first. uuidv7 ids break ties in order."""
        items = self._sources(task_id, only)
        result = await self.db.execute(
            select(items.c.source, items.c.id)
            .order_by(items.c.created_at.desc(), items.c.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count(self, task_id: uuid.UUID, only: ActivityFilter) -> int:
        items = self._sources(task_id, only)
        result = await self.db.execute(select(func.count()).select_from(items))
        return result.scalar_one()

    async def events(self, event_ids: Sequence[uuid.UUID]) -> Sequence[Row[tuple[TaskEvent, User]]]:
        result = await self.db.execute(
            select(TaskEvent, User)
            .join(User, User.user_id == TaskEvent.actor_id)
            .where(TaskEvent.event_id.in_(event_ids))
        )
        return result.all()
