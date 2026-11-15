from pydantic import BaseModel, Field, model_validator

from app.modules.projects.schemas import ProjectCreate
from app.modules.tasks.schemas import EstimateMinutes, TaskDescription, TaskTitle

# Same limits as rag-api's proposals (docs/rag/project-planning-plan.md)
MAX_PLAN_EPICS = 20
MAX_PLAN_TASKS = 150


class PlanTask(BaseModel):
    title: TaskTitle
    description: TaskDescription | None = None
    estimate_minutes: EstimateMinutes | None = None


class PlanEpic(BaseModel):
    title: TaskTitle
    description: TaskDescription | None = None
    tasks: list[PlanTask] = Field(default_factory=list, max_length=MAX_PLAN_TASKS)


class ProjectFromPlan(BaseModel):
    """A new project with its epics and their tasks (a planning reviewed by the user).
    Created in the given order: epics first, then the tasks of each epic."""

    project: ProjectCreate
    epics: list[PlanEpic] = Field(max_length=MAX_PLAN_EPICS)

    @model_validator(mode="after")
    def check_task_count(self) -> "ProjectFromPlan":
        if sum(len(epic.tasks) for epic in self.epics) > MAX_PLAN_TASKS:
            raise ValueError(f"At most {MAX_PLAN_TASKS} tasks")
        return self
