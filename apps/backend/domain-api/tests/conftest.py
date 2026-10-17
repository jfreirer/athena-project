"""Test setup.

Tests run against a throwaway PostgreSQL database: the one in DATABASE_URL with a
``_test`` suffix (override it with TEST_DATABASE_URL). It is recreated and
migrated with Alembic at the start of the session (so the migrations are tested
too) and dropped at the end. Every test starts with empty tables.

The PostgreSQL server of DATABASE_URL must be running (infra/docker).
"""

import asyncio
import os
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import asyncpg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select, text
from sqlalchemy.engine import URL, make_url

from app.core.config import settings

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ADMIN_URL = make_url(settings.database_url)
TEST_URL = (
    make_url(os.environ["TEST_DATABASE_URL"])
    if os.environ.get("TEST_DATABASE_URL")
    else ADMIN_URL.set(database=f"{ADMIN_URL.database}_test")
)
if TEST_URL.database == ADMIN_URL.database:
    raise RuntimeError("The test database must not be the development database")

# Point the app (and Alembic's env.py) to the test database BEFORE the engine is used
settings.database_url = TEST_URL.render_as_string(hide_password=False)

from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.core import database  # noqa: E402
from app.core.security import encode_jwt, hash_password  # noqa: E402

# NullPool: every request opens its own connection, so connections never outlive
# the event loop of the test that created them
database.engine = create_async_engine(settings.database_url, poolclass=NullPool)
database.AsyncSessionLocal = async_sessionmaker(database.engine, expire_on_commit=False)

from app.main import app  # noqa: E402
from app.modules.memberships.models import Membership, MembershipRole  # noqa: E402
from app.modules.organizations.models import Organization  # noqa: E402
from app.modules.projects.models import Project, ProjectMember, ProjectRole  # noqa: E402
from app.modules.tasks.models import Task, TaskType  # noqa: E402
from app.modules.teams.models import Team, TeamMember  # noqa: E402
from app.modules.time_entries.models import TimeEntry  # noqa: E402
from app.modules.users.models import User  # noqa: E402
from app.modules.workflows.models import WorkflowStatus  # noqa: E402
from app.modules.workflows.service import WorkflowService  # noqa: E402

PASSWORD = "correct-horse-battery"


# DATABASE LIFECYCLE


def _asyncpg_dsn(url: URL) -> str:
    return url.set(drivername="postgresql").render_as_string(hide_password=False)


async def _admin_execute(*statements: str) -> None:
    connection = await asyncpg.connect(_asyncpg_dsn(ADMIN_URL))
    try:
        for statement in statements:
            await connection.execute(statement)
    finally:
        await connection.close()


def recreate_database(name: str) -> None:
    asyncio.run(
        _admin_execute(
            f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)',
            f'CREATE DATABASE "{name}"',
        )
    )


def drop_database(name: str) -> None:
    asyncio.run(_admin_execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def alembic_config() -> Config:
    return Config(str(PROJECT_ROOT / "alembic.ini"))


@pytest.fixture(scope="session", autouse=True)
def test_database():
    recreate_database(TEST_URL.database)
    command.upgrade(alembic_config(), "head")
    yield
    drop_database(TEST_URL.database)


@pytest.fixture
async def db():
    async with database.AsyncSessionLocal() as session:
        await session.execute(
            text(
                "TRUNCATE core.task_events, core.comments, core.time_entries, core.bug_details, core.tasks, core.workflow_transitions, "
                "core.workflow_statuses, core.project_members, core.projects, "
                "core.team_members, core.teams, core.memberships, core.users, "
                "core.organizations CASCADE"
            )
        )
        await session.commit()
        yield session


@pytest.fixture
async def client(db) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


# DATA HELPERS


class Factory:
    """Inserts rows directly (bypassing the API) and commits each one."""

    def __init__(self, session):
        self.session = session

    async def _save(self, row):
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def organization(self, name: str, domain: str | None = None) -> Organization:
        return await self._save(Organization(name=name, domain=domain))

    async def user(
        self,
        email: str,
        *,
        superadmin: bool = False,
        disabled: bool = False,
        with_password: bool = False,
    ) -> User:
        # Hashing is slow: only users that log in through /auth/token need a real hash
        hashed = hash_password(PASSWORD) if with_password else "not-a-valid-hash"
        return await self._save(
            User(
                email=email,
                full_name=email.split("@")[0].title(),
                hashed_password=hashed,
                is_superadmin=superadmin,
                disabled=disabled,
            )
        )

    async def membership(self, user: User, organization: Organization, role: MembershipRole):
        return await self._save(
            Membership(
                user_id=user.user_id, organization_id=organization.organization_id, role=role
            )
        )

    async def team(self, organization: Organization, name: str, author: User) -> Team:
        return await self._save(
            Team(
                organization_id=organization.organization_id,
                name=name,
                created_by=author.user_id,
                updated_by=author.user_id,
            )
        )

    async def team_member(self, team: Team, user: User) -> TeamMember:
        return await self._save(
            TeamMember(
                team_id=team.team_id, user_id=user.user_id, organization_id=team.organization_id
            )
        )

    async def project(
        self, organization: Organization, key: str, name: str, author: User
    ) -> Project:
        """With the default workflow, like the API creates them."""
        project = await self._save(
            Project(
                organization_id=organization.organization_id,
                key=key,
                name=name,
                created_by=author.user_id,
                updated_by=author.user_id,
            )
        )
        await WorkflowService(self.session).create_default_workflow(project)
        await self.session.commit()
        return project

    async def status(self, project: Project, name: str) -> WorkflowStatus:
        """A status of the project's workflow by name (e.g. "Hecho")."""
        result = await self.session.execute(
            select(WorkflowStatus).where(
                WorkflowStatus.project_id == project.project_id, WorkflowStatus.name == name
            )
        )
        return result.scalar_one()

    async def project_member(
        self, project: Project, user: User, role: ProjectRole = ProjectRole.MEMBER
    ) -> ProjectMember:
        return await self._save(
            ProjectMember(
                project_id=project.project_id,
                user_id=user.user_id,
                organization_id=project.organization_id,
                role=role,
            )
        )

    async def task(
        self,
        project: Project,
        title: str,
        author: User,
        *,
        type: TaskType = TaskType.TASK,
        parent: Task | None = None,
        status: str = "Por hacer",
        **fields,
    ) -> Task:
        """Takes the next number of the project, like the API does. ``status``: name of
        a status of the project (default: the initial one)."""
        status_id = (await self.status(project, status)).status_id
        await self.session.refresh(project)
        project.task_counter += 1
        return await self._save(
            Task(
                organization_id=project.organization_id,
                project_id=project.project_id,
                number=project.task_counter,
                type=type,
                parent_id=parent.task_id if parent else None,
                status_id=status_id,
                title=title,
                created_by=author.user_id,
                updated_by=author.user_id,
                **fields,
            )
        )


    async def time_entry(self, task: Task, user: User, minutes: int, work_date=None, **fields):
        """``minutes`` of ``user`` on ``task``, on ``work_date`` (default 2026-10-01)."""
        return await self._save(
            TimeEntry(
                organization_id=task.organization_id,
                project_id=task.project_id,
                task_id=task.task_id,
                task_type=task.type,
                user_id=user.user_id,
                work_date=work_date or date(2026, 10, 1),
                minutes=minutes,
                created_by=user.user_id,
                **fields,
            )
        )


@pytest.fixture
def factory(db) -> Factory:
    return Factory(db)


def auth(user: User, organization: Organization | uuid.UUID | None = None) -> dict[str, str]:
    """Headers of a request made by ``user`` in ``organization`` (the active tenant)."""
    token = encode_jwt({"sub": str(user.user_id)}, expires_delta=timedelta(minutes=5))
    headers = {"Authorization": f"Bearer {token}"}
    if organization is not None:
        organization_id = (
            organization.organization_id if isinstance(organization, Organization) else organization
        )
        headers["X-Organization-Id"] = str(organization_id)
    return headers


@dataclass
class World:
    """Two organizations and one user per access level.

    - superadmin: platform role, no memberships.
    - admin_a / member_a: admin and member of org_a. member_a is in team_a.
    - admin_b: admin of org_b.
    - outsider: active user without memberships.
    """

    org_a: Organization
    org_b: Organization
    superadmin: User
    admin_a: User
    member_a: User
    admin_b: User
    outsider: User
    team_a: Team


@pytest.fixture
async def world(factory: Factory) -> World:
    org_a = await factory.organization("Org A", "a.test")
    org_b = await factory.organization("Org B", "b.test")
    superadmin = await factory.user("root@platform.example.com", superadmin=True)
    admin_a = await factory.user("admin@a.example.com")
    member_a = await factory.user("member@a.example.com")
    admin_b = await factory.user("admin@b.example.com")
    outsider = await factory.user("outsider@nowhere.example.com")
    await factory.membership(admin_a, org_a, MembershipRole.ADMIN)
    await factory.membership(member_a, org_a, MembershipRole.MEMBER)
    await factory.membership(admin_b, org_b, MembershipRole.ADMIN)
    team_a = await factory.team(org_a, "Backend", admin_a)
    await factory.team_member(team_a, member_a)
    return World(org_a, org_b, superadmin, admin_a, member_a, admin_b, outsider, team_a)
