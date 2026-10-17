import uuid

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import Project
from app.modules.tasks.exceptions import TaskNotFound
from app.modules.tasks.repository import TaskRepository
from app.modules.users.models import User

from .exceptions import CommentNotFound, NotCommentAuthor
from .models import Comment
from .repository import CommentRepository
from .schemas import CommentCreate, CommentRead, CommentUpdate, UserRefRead


def user_ref(user: User) -> UserRefRead:
    return UserRefRead(user_id=user.user_id, email=user.email, full_name=user.full_name)


def comment_read(comment: Comment, author: User) -> CommentRead:
    return CommentRead(
        comment_id=comment.comment_id,
        task_id=comment.task_id,
        author=user_ref(author),
        body=comment.body,
        created_at=comment.created_at,
        edited_at=comment.edited_at,
    )


class CommentService:
    """Comments on a project and on its work items. The caller has already checked
    access to the project (``ProjectContext``). Only flushes: the caller commits."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = CommentRepository(db)
        self.tasks = TaskRepository(db)

    async def list_for_project(
        self, project: Project, *, limit: int, offset: int
    ) -> tuple[list[CommentRead], int]:
        rows = await self.repository.list_for_project(project.project_id, limit=limit, offset=offset)
        total = await self.repository.count_for_project(project.project_id)
        return [comment_read(*row) for row in rows], total

    async def _read(self, comment_id: uuid.UUID) -> CommentRead:
        [row] = await self.repository.get_rows([comment_id])
        return comment_read(*row)

    async def create(
        self,
        project: Project,
        data: CommentCreate,
        author_id: uuid.UUID,
        *,
        task_number: int | None = None,
    ) -> CommentRead:
        """On the project, or on its task ``task_number``."""
        task_id = None
        if task_number is not None:
            task = await self.tasks.get(project.project_id, task_number)
            if task is None:
                raise TaskNotFound(task_number)
            task_id = task.task_id

        comment = Comment(
            organization_id=project.organization_id,
            project_id=project.project_id,
            task_id=task_id,
            author_id=author_id,
            body=data.body,
        )
        try:
            async with self.db.begin_nested():
                await self.repository.add(comment)
        except IntegrityError as exc:
            # The task was deleted meanwhile
            raise TaskNotFound(task_number) from exc
        return await self._read(comment.comment_id)

    async def _get(self, project: Project, comment_id: uuid.UUID) -> Comment:
        comment = await self.repository.get(project.project_id, comment_id)
        if comment is None:
            raise CommentNotFound(comment_id)
        return comment

    async def update(
        self, project: Project, comment_id: uuid.UUID, data: CommentUpdate, user_id: uuid.UUID
    ) -> CommentRead:
        """Only its author edits a comment."""
        comment = await self._get(project, comment_id)
        if comment.author_id != user_id:
            raise NotCommentAuthor()
        if comment.body != data.body:
            comment.body = data.body
            comment.edited_at = func.now()
            await self.db.flush()
            await self.db.refresh(comment)
        return await self._read(comment.comment_id)

    async def delete(
        self, project: Project, comment_id: uuid.UUID, user_id: uuid.UUID, *, is_admin: bool
    ) -> None:
        """Its author, or an admin of the project (or of the organization)."""
        comment = await self._get(project, comment_id)
        if comment.author_id != user_id and not is_admin:
            raise NotCommentAuthor()
        await self.repository.delete(comment)
