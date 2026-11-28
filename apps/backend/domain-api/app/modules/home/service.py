import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comments.service import comment_read, user_ref
from app.modules.memberships.dependencies import TenantContext
from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, capped_project_role
from app.modules.projects.repository import ProjectRepository
from app.modules.tasks.models import Task
from app.modules.tasks.repository import AssignedFilters, TaskRepository
from app.modules.tasks.service import task_identifier, task_read
from app.modules.workflows.statuses import StatusCategory
from app.modules.activity.schemas import TaskEventRead

from .repository import HomeRepository
from .schemas import (
    UPCOMING_DAYS,
    DueFilter,
    HomeActivityRead,
    HomeProjectRead,
    HomeSummaryRead,
    HomeTaskRead,
    ProjectRefRead,
    TaskRefRead,
)

# What counts as work still to do
OPEN_CATEGORIES = (StatusCategory.TODO, StatusCategory.IN_PROGRESS)


def _project_ref(project: Project) -> ProjectRefRead:
    return ProjectRefRead(project_id=project.project_id, key=project.key, name=project.name)


def _task_ref(project: Project, task: Task) -> TaskRefRead:
    return TaskRefRead(
        task_id=task.task_id,
        number=task.number,
        identifier=task_identifier(project.key, task.number),
        type=task.type,
        title=task.title,
    )


class HomeService:
    """What the home page shows: the work, projects and activity of the current user in the
    active organization. Read-only.

    Dates are relative to ``today``, the day in the user's time zone (the server does not
    know it), and weeks run from Monday to Sunday.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = HomeRepository(db)
        self.tasks = TaskRepository(db)
        self.projects = ProjectRepository(db)

    async def summary(self, tenant: TenantContext, today: datetime.date) -> HomeSummaryRead:
        organization_id, user_id = tenant.organization_id, tenant.user.user_id
        week_start = today - datetime.timedelta(days=today.weekday())
        open_tasks, in_progress, overdue, upcoming = await self.repository.task_counts(
            organization_id, user_id, today, today + datetime.timedelta(days=UPCOMING_DAYS)
        )
        week, previous = await self.repository.logged_minutes(
            organization_id, user_id, week_start, week_start - datetime.timedelta(days=7)
        )
        return HomeSummaryRead(
            open_tasks=open_tasks,
            in_progress_tasks=in_progress,
            overdue_tasks=overdue,
            upcoming_tasks=upcoming,
            projects=await self.repository.count_projects(organization_id, user_id),
            logged_minutes_week=week,
            logged_minutes_prev_week=previous,
            week_start=week_start,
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

    async def list_activity(
        self, tenant: TenantContext, *, limit: int, offset: int
    ) -> tuple[list[HomeActivityRead], int]:
        """Comments and history of the projects the user belongs to (every project of the
        organization only for its admins), newest first. Like the rest of Inicio, it is
        about the user's own work: a Project Manager sees every project in the project
        list, but not its activity here."""
        organization_id = tenant.organization_id
        visible = self.projects.visible_project_ids(
            organization_id,
            None if tenant.has_role(MembershipRole.ADMIN) else tenant.user.user_id,
        )
        page = await self.repository.activity_page(
            organization_id, visible, limit=limit, offset=offset
        )
        total = await self.repository.activity_count(organization_id, visible)

        event_ids = [item_id for source, item_id in page if source == "event"]
        comment_ids = [item_id for source, item_id in page if source == "comment"]
        events = {
            event.event_id: HomeActivityRead(
                type="event",
                created_at=event.created_at,
                project=_project_ref(project),
                task=_task_ref(project, task),
                event=TaskEventRead(
                    event_id=event.event_id,
                    kind=event.kind,
                    data=event.data,
                    actor=user_ref(actor),
                    created_at=event.created_at,
                ),
            )
            for event, actor, task, project in (
                await self.repository.events(event_ids) if event_ids else []
            )
        }
        comments = {
            comment.comment_id: HomeActivityRead(
                type="comment",
                created_at=comment.created_at,
                project=_project_ref(project),
                task=_task_ref(project, task) if task is not None else None,
                comment=comment_read(comment, author),
            )
            for comment, author, task, project in (
                await self.repository.comments(comment_ids) if comment_ids else []
            )
        }
        items = [(events if source == "event" else comments)[item_id] for source, item_id in page]
        return items, total
