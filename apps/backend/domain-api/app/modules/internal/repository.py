"""Queries of the internal endpoints. Always filtered by the organization and the
projects sent by rag-api."""

import datetime
import uuid
from collections.abc import Sequence

from sqlalchemy import Row, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.models import TaskEvent, TaskEventKind
from app.modules.comments.models import Comment
from app.modules.projects.models import Project, ProjectMember
from app.modules.tasks.models import BugDetails, BugResolution, Task, TaskType
from app.modules.time_entries.repository import logged_minutes_of
from app.modules.users.models import User
from app.modules.workflows.statuses import StatusCategory, category_of


class InternalRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def task_effort(
        self,
        organization_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> Sequence[Row]:
        if not project_ids or not task_ids:
            return []
        result = await self.db.execute(
            select(
                Task.task_id,
                Task.project_id,
                Project.key.label("project_key"),
                Project.name.label("project_name"),
                Task.number,
                Task.type,
                Task.title,
                category_of(Task.status_id).label("status_category"),
                Task.estimate_minutes,
                logged_minutes_of(Task.task_id).label("actual_minutes"),
            )
            .join(Project, Project.project_id == Task.project_id)
            .where(
                Task.organization_id == organization_id,
                Task.project_id.in_(project_ids),
                Task.task_id.in_(task_ids),
            )
        )
        return result.all()

    async def finished_estimates(
        self, organization_id: uuid.UUID, project_id: uuid.UUID, limit: int
    ) -> Sequence[Row]:
        result = await self.db.execute(
            select(
                Task.task_id,
                Task.project_id,
                Project.key.label("project_key"),
                Project.name.label("project_name"),
                Task.number,
                Task.type,
                Task.title,
                category_of(Task.status_id).label("status_category"),
                Task.estimate_minutes,
                logged_minutes_of(Task.task_id).label("actual_minutes"),
            )
            .join(Project, Project.project_id == Task.project_id)
            .where(
                Task.organization_id == organization_id,
                Task.project_id == project_id,
                Task.type.in_([TaskType.TASK, TaskType.BUG]),
                Task.estimate_minutes.is_not(None),
                category_of(Task.status_id) == StatusCategory.DONE,
            )
            .order_by(Task.updated_at.desc(), Task.task_id)
            .limit(limit)
        )
        return result.all()

    async def task_assignees(
        self,
        organization_id: uuid.UUID,
        project_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> Sequence[Row]:
        if not project_ids or not task_ids:
            return []
        result = await self.db.execute(
            select(
                Task.task_id,
                Project.key.label("project_key"),
                Task.number,
                Task.title,
                category_of(Task.status_id).label("status_category"),
                Task.assignee_id,
                User.full_name,
                User.email,
                ProjectMember.user_id.is_not(None).label("assignee_is_member"),
            )
            .join(Project, Project.project_id == Task.project_id)
            .outerjoin(User, User.user_id == Task.assignee_id)
            .outerjoin(
                ProjectMember,
                (ProjectMember.project_id == project_id)
                & (ProjectMember.user_id == Task.assignee_id),
            )
            .where(
                Task.organization_id == organization_id,
                Task.project_id.in_(project_ids),
                Task.task_id.in_(task_ids),
            )
        )
        return result.all()

    # BUGS

    async def bug_snapshot(
        self, organization_id: uuid.UUID, project_id: uuid.UUID, number: int
    ) -> Row | None:
        result = await self.db.execute(
            select(
                Task.task_id,
                Task.type,
                Task.title,
                Task.description,
                Project.key.label("project_key"),
                Task.number,
                category_of(Task.status_id).label("status_category"),
                BugDetails.severity,
                BugDetails.steps_to_reproduce,
                BugDetails.environment,
                BugDetails.affected_version,
            )
            .join(Project, Project.project_id == Task.project_id)
            .outerjoin(BugDetails, BugDetails.task_id == Task.task_id)
            .where(
                Task.organization_id == organization_id,
                Task.project_id == project_id,
                Task.number == number,
            )
        )
        return result.one_or_none()

    async def resolved_bugs(
        self,
        organization_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> Sequence[Row]:
        """Finished bugs, fixed or without a documented resolution."""
        if not project_ids or not task_ids:
            return []
        result = await self.db.execute(
            select(
                Task.task_id,
                Task.project_id,
                Project.name.label("project_name"),
                Project.key.label("project_key"),
                Task.number,
                Task.title,
                Task.description,
                BugDetails.steps_to_reproduce,
                BugDetails.environment,
                BugDetails.resolution,
                BugDetails.root_cause,
                BugDetails.resolution_summary,
                BugDetails.fixed_in_version,
            )
            .join(Project, Project.project_id == Task.project_id)
            .outerjoin(BugDetails, BugDetails.task_id == Task.task_id)
            .where(
                Task.organization_id == organization_id,
                Task.project_id.in_(project_ids),
                Task.task_id.in_(task_ids),
                Task.type == TaskType.BUG,
                category_of(Task.status_id) == StatusCategory.DONE,
                or_(
                    BugDetails.resolution.is_(None),
                    BugDetails.resolution == BugResolution.FIXED,
                ),
            )
        )
        return result.all()

    async def recent_comments(
        self, task_ids: Sequence[uuid.UUID], limit: int
    ) -> dict[uuid.UUID, list[Row]]:
        """The last ``limit`` comments of each work item, oldest first."""
        if not task_ids or limit == 0:
            return {}
        ranked = (
            select(
                Comment.task_id,
                Comment.body,
                Comment.created_at,
                func.coalesce(User.full_name, User.email).label("author"),
                func.row_number()
                .over(
                    partition_by=Comment.task_id,
                    order_by=(Comment.created_at.desc(), Comment.comment_id.desc()),
                )
                .label("position"),
            )
            .join(User, User.user_id == Comment.author_id)
            .where(Comment.task_id.in_(task_ids))
            .subquery()
        )
        rows = await self.db.execute(
            select(ranked)
            .where(ranked.c.position <= limit)
            .order_by(ranked.c.task_id, ranked.c.created_at)
        )
        comments: dict[uuid.UUID, list[Row]] = {}
        for row in rows:
            comments.setdefault(row.task_id, []).append(row)
        return comments

    async def subtask_titles(self, task_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
        if not task_ids:
            return {}
        rows = await self.db.execute(
            select(Task.parent_id, Task.title)
            .where(Task.parent_id.in_(task_ids), Task.type == TaskType.SUBTASK)
            .order_by(Task.parent_id, Task.number)
        )
        titles: dict[uuid.UUID, list[str]] = {}
        for parent_id, title in rows:
            titles.setdefault(parent_id, []).append(title)
        return titles

    async def closed_at(self, task_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, datetime.datetime]:
        """When each work item was last moved to a finished status (from its history)."""
        if not task_ids:
            return {}
        rows = await self.db.execute(
            select(TaskEvent.task_id, func.max(TaskEvent.created_at))
            .where(
                TaskEvent.task_id.in_(task_ids),
                TaskEvent.kind == TaskEventKind.FIELD_CHANGED,
                TaskEvent.data["field"].astext == "status",
                TaskEvent.data["to"]["category"].astext == StatusCategory.DONE.value,
            )
            .group_by(TaskEvent.task_id)
        )
        return dict(rows.all())

    # PROJECTS

    async def projects(self, organization_id: uuid.UUID, project_ids: Sequence[uuid.UUID]):
        if not project_ids:
            return []
        result = await self.db.execute(
            select(Project).where(
                Project.organization_id == organization_id, Project.project_id.in_(project_ids)
            )
        )
        return result.scalars().all()

    async def project_items(self, project_id: uuid.UUID, limit: int) -> Sequence[Row]:
        """Epics, tasks and bugs of a project (subtasks count in their parent's time)."""
        result = await self.db.execute(
            select(
                Task.task_id,
                Task.parent_id,
                Task.number,
                Task.type,
                Task.title,
                Task.description,
                category_of(Task.status_id).label("status_category"),
                Task.estimate_minutes,
                logged_minutes_of(Task.task_id).label("actual_minutes"),
            )
            .where(Task.project_id == project_id, Task.type != TaskType.SUBTASK)
            .order_by(Task.number.desc())
            .limit(limit)
        )
        return sorted(result.all(), key=lambda row: row.number)
