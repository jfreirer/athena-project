import datetime
import uuid
from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import Project, ProjectMember, ProjectRole
from app.modules.tasks.models import Task, TaskType
from app.modules.workflows.statuses import StatusCategory, category_of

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
        open_task = category_of(Task.status_id) != StatusCategory.DONE
        result = await self.db.execute(
            select(
                func.count().filter(open_task),
                func.count().filter(category_of(Task.status_id) == StatusCategory.IN_PROGRESS),
                func.count().filter(open_task, Task.due_date < today),
                func.count().filter(open_task, Task.due_date.between(today, upcoming_until)),
            )
            .select_from(Task)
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

    # Projects

    async def list_projects(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, *, limit: int, offset: int
    ) -> Sequence[Row[tuple[Project, ProjectRole, int, int, int, int]]]:
        """Projects the user is a member of: with their members and progress. Those where the
        user has the most unfinished work first."""
        open_status = category_of(Task.status_id) != StatusCategory.DONE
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
            work_items.where(category_of(Task.status_id) == StatusCategory.DONE)
            .scalar_subquery()
        )
        my_open_tasks = (
            select(func.count())
            .select_from(Task)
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
