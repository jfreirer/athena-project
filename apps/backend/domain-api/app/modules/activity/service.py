from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.repository import CommentRepository
from app.modules.comments.service import comment_read, user_ref
from app.modules.projects.models import Project
from app.modules.tasks.exceptions import TaskNotFound
from app.modules.tasks.repository import TaskRepository

from .repository import ActivityRepository
from .schemas import ActivityFilter, ActivityItemRead, TaskEventRead


class ActivityService:
    """Timeline of a work item: comments and history, newest first."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = ActivityRepository(db)
        self.comments = CommentRepository(db)
        self.tasks = TaskRepository(db)

    async def list_for_task(
        self, project: Project, number: int, only: ActivityFilter, *, limit: int, offset: int
    ) -> tuple[list[ActivityItemRead], int]:
        task = await self.tasks.get(project.project_id, number)
        if task is None:
            raise TaskNotFound(number)

        page = await self.repository.page(task.task_id, only, limit=limit, offset=offset)
        total = await self.repository.count(task.task_id, only)

        comment_ids = [item_id for source, item_id in page if source == "comment"]
        event_ids = [item_id for source, item_id in page if source == "event"]
        comments = {
            comment.comment_id: comment_read(comment, author)
            for comment, author in (await self.comments.get_rows(comment_ids) if comment_ids else [])
        }
        events = {
            event.event_id: TaskEventRead(
                event_id=event.event_id,
                kind=event.kind,
                data=event.data,
                actor=user_ref(actor),
                created_at=event.created_at,
            )
            for event, actor in (await self.repository.events(event_ids) if event_ids else [])
        }

        items = []
        for source, item_id in page:
            if source == "comment":
                comment = comments[item_id]
                items.append(
                    ActivityItemRead(type="comment", created_at=comment.created_at, comment=comment)
                )
            else:
                event = events[item_id]
                items.append(ActivityItemRead(type="event", created_at=event.created_at, event=event))
        return items, total
