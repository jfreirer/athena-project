from fastapi import APIRouter

from app.core.dependencies import DBSession
from app.modules.projects.dependencies import ProjectViewer

from .schemas import WorkflowRead
from .service import WorkflowService

# The workflow is the same for every project: its statuses and the allowed transitions.
# Any project role can read it; nobody changes it.
router = APIRouter(
    prefix="/projects/{project_id}/workflow",
    tags=["Workflow"],
)


@router.get("", response_model=WorkflowRead)
async def get_workflow(context: ProjectViewer, db: DBSession):
    """Statuses in order (with how many tasks of the project are in each) and allowed transitions."""
    return await WorkflowService(db).get_workflow(context.project)
