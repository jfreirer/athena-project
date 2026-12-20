import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import DBSession
from app.modules.projects.dependencies import ProjectViewer
from app.modules.time_entries.router import MAX_REPORT_DAYS

from .schemas import AnalysisRead
from .service import project_analysis

router = APIRouter(tags=["Analysis"])


@router.get("/projects/{project_id}/analysis", response_model=AnalysisRead)
async def get_analysis(
    context: ProjectViewer,
    db: DBSession,
    date_from: Annotated[datetime.date | None, Query(alias="from", description="First day (included)")] = None,
    date_to: Annotated[datetime.date | None, Query(alias="to", description="Last day (included)")] = None,
):
    """Flow of the tasks and bugs, estimates against the time they took, and the backlog, for
    a period. Read only: any project role."""
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="The period starts after it ends",
            )
        if (date_to - date_from).days > MAX_REPORT_DAYS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="The period cannot be longer than 5 years",
            )
    return await project_analysis(db, context.project, date_from, date_to)
