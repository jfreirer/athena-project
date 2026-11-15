import datetime
import uuid
from collections.abc import Sequence

from sqlalchemy import Row, Select, func, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.models import TaskEvent
from app.modules.comments.models import Comment
from app.modules.projects.models import Project, ProjectMember, ProjectRole
from app.modules.tasks.models import Task, TaskType
from app.modules.time_entries.models import TimeEntry
from app.modules.users.models import User
from app.modules.workflows.models import StatusCategory, WorkflowStatus

# Row of the summary: open, in progress, overdue, upcoming
SummaryCounts = Row[tuple[int, int, int, int]]


class HomeRepository:
    """Queries of the home page: figures and feeds of one user across projects.

    Every query filters by organization_id (tenant isolation). Never commits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # Summary

    async def task_counts(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        today: datetime.date,
        upcoming_until: datetime.date,
    ) -> SummaryCounts:
        """Unfinished tasks assigned to the user: all, in progress, overdue and upcoming."""
        open_task = WorkflowStatus.category != StatusCategory.DONE
        result = await self.db.execute(
            select(
                func.count().filter(open_task),
                func.count().filter(WorkflowStatus.category == StatusCategory.IN_PROGRESS),
                func.count().filter(open_task, Task.due_date < today),
                func.count().filter(open_task, Task.due_date.between(today, upcoming_until)),
            )
            .select_from(Task)
            .join(WorkflowStatus, WorkflowStatus.status_id == Task.status_id)
            .where(Task.organization_id == organization_id, Task.assignee_id == user_id)
        )
        return result.one()

    async def count_projects(self, organization_id: uuid.UUID, user_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count()).where(
                ProjectMember.organization_id == organization_id,
                ProjectMember.user_id == user_id,
            )
        )
        return result.scalar_one()

    async def logged_minutes(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        week_start: datetime.date,
        prev_week_start: datetime.date,
    ) -> tuple[int, int]:
        """Minutes logged by the user from ``week_start`` on, and in the week before."""
        this_week = TimeEntry.work_date >= week_start
        prev_week = TimeEntry.work_date.between(
            prev_week_start, week_start - datetime.timedelta(days=1)
        )
        result = await self.db.execute(
            select(
                func.coalesce(func.sum(TimeEntry.minutes).filter(this_week), 0),
                func.coalesce(func.sum(TimeEntry.minutes).filter(prev_week), 0),
            ).where(
                TimeEntry.organization_id == organization_id,
                TimeEntry.user_id == user_id,
                TimeEntry.work_date >= prev_week_start,
            )
        )
        week, previous = result.one()
        return week, previous

    # Projects

    async def list_projects(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[Row[tuple[Project, ProjectRole, int, int, int, int]]]:
        """Projects the user is a member of: with their members and progress. Those where the
        user has the most unfinished work first."""
        open_status = WorkflowStatus.category != StatusCategory.DONE
        member_count = (
            select(func.count())
            .select_from(ProjectMember)
            .where(ProjectMember.project_id == Project.project_id)
            .correlate(Project)
            .scalar_subquery()
        )
        work_items = (
            select(func.count())
            .select_from(Task)
            .where(
                Task.project_id == Project.project_id,
                Task.type.in_([TaskType.TASK, TaskType.BUG]),
            )
            .correlate(Project)
        )
        total_tasks = work_items.scalar_subquery()
        done_tasks = (
            work_items.join(WorkflowStatus, WorkflowStatus.status_id == Task.status_id)
            .where(WorkflowStatus.category == StatusCategory.DONE)
            .scalar_subquery()
        )
        my_open_tasks = (
            select(func.count())
            .select_from(Task)
            .join(WorkflowStatus, WorkflowStatus.status_id == Task.status_id)
            .where(
                Task.project_id == Project.project_id,
                Task.assignee_id == user_id,
                open_status,
            )
            .correlate(Project)
            .scalar_subquery()
        )
        result = await self.db.execute(
            select(Project, ProjectMember.role, member_count, total_tasks, done_tasks, my_open_tasks)
            .join(
                ProjectMember,
                (ProjectMember.project_id == Project.project_id)
                & (ProjectMember.user_id == user_id),
            )
            .where(Project.organization_id == organization_id)
            .order_by(my_open_tasks.desc(), func.lower(Project.name), Project.project_id)
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    # Activity

    @staticmethod
    def _sources(organization_id: uuid.UUID, project_ids: Select):
        """(source, id, created_at) of the comments and events of the given projects."""
        return union_all(
            select(
                literal("comment").label("source"),
                Comment.comment_id.label("id"),
                Comment.created_at.label("created_at"),
            ).where(
                Comment.organization_id == organization_id, Comment.project_id.in_(project_ids)
            ),
            select(
                literal("event").label("source"),
                TaskEvent.event_id.label("id"),
                TaskEvent.created_at.label("created_at"),
            ).where(
                TaskEvent.organization_id == organization_id,
                TaskEvent.project_id.in_(project_ids),
            ),
        ).subquery()

    async def activity_page(
        self, organization_id: uuid.UUID, project_ids: Select, *, limit: int, offset: int
    ) -> Sequence[Row[tuple[str, uuid.UUID]]]:
        """One page of comments and events, newest first. uuidv7 ids break ties in order."""
        items = self._sources(organization_id, project_ids)
        result = await self.db.execute(
            select(items.c.source, items.c.id)
            .order_by(items.c.created_at.desc(), items.c.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def activity_count(self, organization_id: uuid.UUID, project_ids: Select) -> int:
        items = self._sources(organization_id, project_ids)
        result = await self.db.execute(select(func.count()).select_from(items))
        return result.scalar_one()

    async def events(
        self, event_ids: Sequence[uuid.UUID]
    ) -> Sequence[Row[tuple[TaskEvent, User, Task, Project]]]:
        result = await self.db.execute(
            select(TaskEvent, User, Task, Project)
            .join(User, User.user_id == TaskEvent.actor_id)
            .join(Task, Task.task_id == TaskEvent.task_id)
            .join(Project, Project.project_id == TaskEvent.project_id)
            .where(TaskEvent.event_id.in_(event_ids))
        )
        return result.all()

    async def comments(
        self, comment_ids: Sequence[uuid.UUID]
    ) -> Sequence[Row[tuple[Comment, User, Task | None, Project]]]:
        result = await self.db.execute(
            select(Comment, User, Task, Project)
            .join(User, User.user_id == Comment.author_id)
            .outerjoin(Task, Task.task_id == Comment.task_id)
            .join(Project, Project.project_id == Comment.project_id)
            .where(Comment.comment_id.in_(comment_ids))
        )
        return result.all()
