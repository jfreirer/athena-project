import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.memberships.dependencies import TenantContext
from app.modules.projects.models import Project, capped_project_role
from app.modules.tasks.repository import AssignedFilters, TaskRepository
from app.modules.tasks.service import task_read
from app.modules.workflows.statuses import StatusCategory

from .repository import HomeRepository
from .schemas import (
    UPCOMING_DAYS,
    DueFilter,
    HomeProjectRead,
    HomeSummaryRead,
    HomeTaskRead,
    ProjectRefRead,
)

# What counts as work still to do
OPEN_CATEGORIES = (StatusCategory.TODO, StatusCategory.IN_PROGRESS)


def _project_ref(project: Project) -> ProjectRefRead:
    return ProjectRefRead(project_id=project.project_id, key=project.key, name=project.name)


class HomeService:
    """What the home page shows: the work and projects of the current user in the
    active organization. Read-only.

    Dates are relative to ``today``, the day in the user's time zone (the server does not
    know it).
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = HomeRepository(db)
        self.tasks = TaskRepository(db)

    async def summary(self, tenant: TenantContext, today: datetime.date) -> HomeSummaryRead:
        organization_id, user_id = tenant.organization_id, tenant.user.user_id
        open_tasks, in_progress, overdue, upcoming = await self.repository.task_counts(
            organization_id, user_id, today, today + datetime.timedelta(days=UPCOMING_DAYS)
        )
        return HomeSummaryRead(
            open_tasks=open_tasks,
            in_progress_tasks=in_progress,
            overdue_tasks=overdue,
            upcoming_tasks=upcoming,
            projects=await self.repository.count_projects(organization_id, user_id),
        )

    async def list_tasks(
        self,
        tenant: TenantContext,
        today: datetime.date,
        *,
        status_categories: list[StatusCategory],
        due: DueFilter | None,
        limit: int,
        offset: int,
    ) -> tuple[list[HomeTaskRead], int]:
        """Tasks assigned to the user: the unfinished ones unless ``status_categories`` says
        otherwise. ``due`` only looks at unfinished tasks."""
        categories = tuple(status_categories) if status_categories and due is None else OPEN_CATEGORIES
        due_from = due_to = None
        if due == DueFilter.OVERDUE:
            due_to = today - datetime.timedelta(days=1)
        elif due == DueFilter.UPCOMING:
            due_from, due_to = today, today + datetime.timedelta(days=UPCOMING_DAYS)
        filters = AssignedFilters(categories, due_from, due_to)

        organization_id, user_id = tenant.organization_id, tenant.user.user_id
        rows = await self.tasks.list_assigned_rows(
            organization_id, user_id, filters, limit=limit, offset=offset
        )
        total = await self.tasks.count_assigned(organization_id, user_id, filters)
        items = []
        for row in rows:
            *task_row, project, role = row
            read = task_read(project.key, task_row)
            items.append(
                HomeTaskRead(
                    **read.model_dump(),
                    project=_project_ref(project),
                    project_role=capped_project_role(tenant.role, role),
                )
            )
        return items, total

    async def list_projects(
        self, tenant: TenantContext, *, limit: int, offset: int
    ) -> tuple[list[HomeProjectRead], int]:
        organization_id, user_id = tenant.organization_id, tenant.user.user_id
        rows = await self.repository.list_projects(
            organization_id, user_id, limit=limit, offset=offset
        )
        items = [
            HomeProjectRead(
                project_id=project.project_id,
                key=project.key,
                name=project.name,
                description=project.description,
                role=capped_project_role(tenant.role, role),
                member_count=member_count,
                total_tasks=total_tasks,
                done_tasks=done_tasks,
                my_open_tasks=my_open_tasks,
            )
            for project, role, member_count, total_tasks, done_tasks, my_open_tasks in rows
        ]
        return items, await self.repository.count_projects(organization_id, user_id)
