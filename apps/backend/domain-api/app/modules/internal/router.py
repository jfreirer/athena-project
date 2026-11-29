from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.tasks.models import TaskType

from .dependencies import InternalService
from .repository import InternalRepository
from .schemas import (
    MAX_ITEMS_PER_PROJECT,
    MAX_TEXT_CHARS,
    BugSnapshot,
    BugSnapshotRequest,
    FinishedEstimatesRequest,
    CommentSnapshot,
    ProjectStructure,
    ProjectStructureRequest,
    ProjectStructureResponse,
    ResolutionContextRequest,
    ResolutionContextResponse,
    ResolvedBug,
    StructureEpic,
    StructureItem,
    TaskAssignee,
    TaskAssigneesRequest,
    TaskAssigneesResponse,
    TaskEffort,
    TaskEffortRequest,
    TaskEffortResponse,
)

# Endpoints for rag-api only: authenticated with X-Internal-Token and hidden from
# the public OpenAPI schema. They never return data outside the organization and
# projects in the request (see docs/rag/rag-api-access-plan.md).
router = APIRouter(
    prefix="/internal",
    tags=["Internal"],
    include_in_schema=False,
    dependencies=[InternalService],
)


@router.get("/ping")
async def ping() -> dict[str, str]:
    """Lets rag-api check the connection and the token."""
    return {"status": "ok"}


@router.post("/tasks/effort", response_model=TaskEffortResponse)
async def task_effort(data: TaskEffortRequest, db: DBSession):
    """Estimate, real logged time (with subtasks) and status category of work items.
    Used by the estimate suggestions and the project planning of rag-api."""
    rows = await InternalRepository(db).task_effort(
        data.organization_id, data.project_ids, data.task_ids
    )
    return TaskEffortResponse(
        items=[
            TaskEffort(
                task_id=row.task_id,
                project_id=row.project_id,
                project_key=row.project_key,
                project_name=row.project_name,
                key=f"{row.project_key}-{row.number}",
                type=row.type,
                title=row.title,
                status_category=row.status_category,
                estimate_minutes=row.estimate_minutes,
                actual_minutes=row.actual_minutes,
            )
            for row in rows
        ]
    )


@router.post("/projects/estimate-candidates", response_model=TaskEffortResponse)
async def finished_estimates(data: FinishedEstimatesRequest, db: DBSession):
    """Finished tasks and bugs with an estimate of a project, with their real logged time.
    Used by the estimate review of rag-api."""
    rows = await InternalRepository(db).finished_estimates(
        data.organization_id, data.project_id, data.limit
    )
    return TaskEffortResponse(
        items=[
            TaskEffort(
                task_id=row.task_id,
                project_id=row.project_id,
                project_key=row.project_key,
                project_name=row.project_name,
                key=f"{row.project_key}-{row.number}",
                type=row.type,
                title=row.title,
                status_category=row.status_category,
                estimate_minutes=row.estimate_minutes,
                actual_minutes=row.actual_minutes,
            )
            for row in rows
        ]
    )


@router.post("/tasks/assignees", response_model=TaskAssigneesResponse)
async def task_assignees(data: TaskAssigneesRequest, db: DBSession):
    """Assignee and status category of work items. Used by the assignee suggestions of
    rag-api."""
    rows = await InternalRepository(db).task_assignees(
        data.organization_id, data.project_id, data.project_ids, data.task_ids
    )
    return TaskAssigneesResponse(
        items=[
            TaskAssignee(
                task_id=row.task_id,
                key=f"{row.project_key}-{row.number}",
                title=row.title,
                status_category=row.status_category,
                assignee_id=row.assignee_id,
                assignee_name=(row.full_name or row.email) if row.assignee_id else None,
                assignee_is_member=bool(row.assignee_is_member),
            )
            for row in rows
        ]
    )


def _trim(text: str | None) -> str | None:
    if text is None or len(text) <= MAX_TEXT_CHARS:
        return text
    return text[:MAX_TEXT_CHARS].rstrip() + "…"


def _comments(rows) -> list[CommentSnapshot]:
    return [
        CommentSnapshot(author=row.author, body=_trim(row.body) or "", created_at=row.created_at)
        for row in rows
    ]


@router.post("/bugs/snapshot", response_model=BugSnapshot)
async def bug_snapshot(data: BugSnapshotRequest, db: DBSession):
    """A work item of the project as it is now, with its last comments (input of a
    resolution proposal). 404 if it does not exist in that project and organization."""
    repository = InternalRepository(db)
    row = await repository.bug_snapshot(data.organization_id, data.project_id, data.number)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    comments = await repository.recent_comments([row.task_id], data.max_comments)
    return BugSnapshot(
        task_id=row.task_id,
        key=f"{row.project_key}-{row.number}",
        type=row.type,
        status_category=row.status_category,
        title=row.title,
        description=_trim(row.description),
        severity=row.severity,
        steps_to_reproduce=_trim(row.steps_to_reproduce),
        environment=row.environment,
        affected_version=row.affected_version,
        comments=_comments(comments.get(row.task_id, [])),
    )


@router.post("/bugs/resolution-context", response_model=ResolutionContextResponse)
async def resolution_context(data: ResolutionContextRequest, db: DBSession):
    """Of the given bugs, the resolved ones usable as references (finished, and fixed
    or without a documented resolution), with how they were resolved, their
    subtasks and their last comments. Long texts are trimmed."""
    repository = InternalRepository(db)
    rows = await repository.resolved_bugs(data.organization_id, data.project_ids, data.task_ids)
    task_ids = [row.task_id for row in rows]
    comments = await repository.recent_comments(task_ids, data.max_comments)
    subtasks = await repository.subtask_titles(task_ids)
    closed = await repository.closed_at(task_ids)
    return ResolutionContextResponse(
        items=[
            ResolvedBug(
                task_id=row.task_id,
                project_id=row.project_id,
                project_name=row.project_name,
                key=f"{row.project_key}-{row.number}",
                title=row.title,
                description=_trim(row.description),
                steps_to_reproduce=_trim(row.steps_to_reproduce),
                environment=row.environment,
                resolution=row.resolution,
                root_cause=_trim(row.root_cause),
                resolution_summary=_trim(row.resolution_summary),
                fixed_in_version=row.fixed_in_version,
                closed_at=closed.get(row.task_id),
                subtasks=subtasks.get(row.task_id, []),
                comments=_comments(comments.get(row.task_id, [])),
            )
            for row in rows
        ]
    )


@router.post("/projects/structure", response_model=ProjectStructureResponse)
async def project_structure(data: ProjectStructureRequest, db: DBSession):
    """Epics and tasks of the given projects of the organization, with estimates and
    real logged time (reference projects of a new planning). Long texts trimmed."""
    repository = InternalRepository(db)
    structures = []
    for project in await repository.projects(data.organization_id, data.project_ids):
        rows = await repository.project_items(project.project_id, MAX_ITEMS_PER_PROJECT)

        def item(row) -> StructureItem:
            return StructureItem(
                task_id=row.task_id,
                key=f"{project.key}-{row.number}",
                type=row.type,
                title=row.title,
                description=_trim(row.description),
                status_category=row.status_category,
                estimate_minutes=row.estimate_minutes,
                actual_minutes=row.actual_minutes,
            )

        epics = {
            row.task_id: StructureEpic(**item(row).model_dump(), tasks=[])
            for row in rows
            if row.type == TaskType.EPIC
        }
        loose = []
        work = [row for row in rows if row.type != TaskType.EPIC]
        for row in work:
            if row.parent_id in epics:
                epics[row.parent_id].tasks.append(item(row))
            else:
                loose.append(item(row))
        structures.append(
            ProjectStructure(
                project_id=project.project_id,
                key=project.key,
                name=project.name,
                description=_trim(project.description),
                task_count=len(work),
                estimate_minutes=sum(row.estimate_minutes or 0 for row in work),
                actual_minutes=sum(row.actual_minutes for row in work),
                epics=list(epics.values()),
                tasks_without_epic=loose,
            )
        )
    return ProjectStructureResponse(projects=structures)
