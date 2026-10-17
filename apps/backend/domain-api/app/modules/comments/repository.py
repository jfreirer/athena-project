import uuid
from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User

from .models import Comment


class CommentRepository:
    """Data access for the comments of a project. Never commits."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_for_project(
        self, project_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[Row[tuple[Comment, User]]]:
        """Comments on the project itself (not on its tasks), newest first."""
        result = await self.db.execute(
            select(Comment, User)
            .join(User, User.user_id == Comment.author_id)
            .where(Comment.project_id == project_id, Comment.task_id.is_(None))
            .order_by(Comment.created_at.desc(), Comment.comment_id.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count_for_project(self, project_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count()).where(
                Comment.project_id == project_id, Comment.task_id.is_(None)
            )
        )
        return result.scalar_one()

    async def get(self, project_id: uuid.UUID, comment_id: uuid.UUID) -> Comment | None:
        result = await self.db.execute(
            select(Comment).where(
                Comment.project_id == project_id, Comment.comment_id == comment_id
            )
        )
        return result.scalar_one_or_none()

    async def get_rows(self, comment_ids: Sequence[uuid.UUID]) -> Sequence[Row[tuple[Comment, User]]]:
        result = await self.db.execute(
            select(Comment, User)
            .join(User, User.user_id == Comment.author_id)
            .where(Comment.comment_id.in_(comment_ids))
        )
        return result.all()

    async def add(self, comment: Comment) -> None:
        self.db.add(comment)
        await self.db.flush()

    async def delete(self, comment: Comment) -> None:
        await self.db.delete(comment)
        await self.db.flush()
