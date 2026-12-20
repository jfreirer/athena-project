"""Creating a project from a planning proposed by rag-api and reviewed by the user
(docs/rag/project-planning-plan.md). Everything in one transaction: if any task
fails, nothing is created."""

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.memberships.dependencies import ProjectCreator
from app.modules.projects.exceptions import (
    ProjectKeyAlreadyExists,
    ProjectNameAlreadyExists,
)
from app.modules.projects.models import ProjectRole
from app.modules.projects.schemas import MyProjectRead
from app.modules.projects.service import ProjectService, my_project_read
from app.modules.tasks.models import TaskType
from app.modules.tasks.schemas import TaskCreate
from app.modules.tasks.service import TaskService

from .schemas import ProjectFromPlan

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/from-plan", response_model=MyProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project_from_plan(data: ProjectFromPlan, tenant: ProjectCreator, db: DBSession):
    """Creates the project (like ``POST /projects``) and its epics and tasks, numbered
    in the order received, in the initial status and with medium priority. 409 if
    the key or the name already exist."""
    add_creator = tenant.role is not None
    actor_id = tenant.user.user_id
    try:
        project = await ProjectService(db).create_project(
            tenant.organization_id,
            data.project,
            actor_id=actor_id,
            add_creator_as_admin=add_creator,
        )
    except ProjectKeyAlreadyExists as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A project with key '{exc.key}' already exists in this organization",
        )
    except ProjectNameAlreadyExists as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A project named '{exc.name}' already exists in this organization",
        )

    tasks = TaskService(db)
    for epic in data.epics:
        created = await tasks.create_task(
            project,
            TaskCreate(type=TaskType.EPIC, title=epic.title, description=epic.description),
            actor_id,
        )
        for task in epic.tasks:
            await tasks.create_task(
                project,
                TaskCreate(
                    type=TaskType.TASK,
                    title=task.title,
                    description=task.description,
                    estimate_minutes=task.estimate_minutes,
                    parent_number=created.number,
                ),
                actor_id,
            )
    await db.commit()
    await db.refresh(project)
    return my_project_read(project, ProjectRole.ADMIN if add_creator else None)
