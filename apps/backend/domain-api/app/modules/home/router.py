import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import DBSession
from app.core.pagination import Page, Pagination
from app.modules.memberships.dependencies import CurrentTenant
from app.modules.workflows.statuses import StatusCategory

from .schemas import (
    DueFilter,
    HomeActivityRead,
    HomeProjectRead,
    HomeSummaryRead,
    HomeTaskRead,
)
from .service import HomeService

# The home page: the work, projects and activity of the current user in the active
# organization. Any member (or superadmin) of it.
router = APIRouter(prefix="/home", tags=["Home"])

# The day in the user's time zone: the API only knows the server's
Today = Annotated[
    datetime.date | None,
    Query(description="Today in the user's time zone (YYYY-MM-DD); by default the server's"),
]


@router.get("/summary", response_model=HomeSummaryRead)
async def summary(tenant: CurrentTenant, db: DBSession, today: Today = None):
    """Unfinished, in progress, overdue and upcoming tasks assigned to the user, their
    projects and the time they logged this week and the previous one."""
    return await HomeService(db).summary(tenant, today or datetime.date.today())


@router.get("/tasks", response_model=Page[HomeTaskRead])
async def my_tasks(
    tenant: CurrentTenant,
    pagination: Pagination,
    db: DBSession,
    today: Today = None,
    status_category: Annotated[
        list[StatusCategory] | None,
        Query(description="Statuses of any of these categories; by default todo and in_progress"),
    ] = None,
    due: Annotated[
        DueFilter | None,
        Query(description="Only unfinished tasks that are overdue or due in the next 7 days"),
    ] = None,
):
    """Tasks assigned to the user in any project, closest due date first."""
    items, total = await HomeService(db).list_tasks(
        tenant,
        today or datetime.date.today(),
        status_categories=status_category or [],
        due=due,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return Page.build(items, total, pagination)


@router.get("/projects", response_model=Page[HomeProjectRead])
async def my_projects(tenant: CurrentTenant, pagination: Pagination, db: DBSession):
    """Projects the user is a member of, with their progress. Those where the user has the
    most unfinished work first."""
    items, total = await HomeService(db).list_projects(
        tenant, limit=pagination.limit, offset=pagination.offset
    )
    return Page.build(items, total, pagination)


@router.get("/activity", response_model=Page[HomeActivityRead])
async def recent_activity(tenant: CurrentTenant, pagination: Pagination, db: DBSession):
    """Comments and history of the projects the user can see, newest first."""
    items, total = await HomeService(db).list_activity(
        tenant, limit=pagination.limit, offset=pagination.offset
    )
    return Page.build(items, total, pagination)
