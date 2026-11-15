"""Test setup.

Tests run against a throwaway PostgreSQL database: the one in DATABASE_URL with a
``_rag_test`` suffix (override it with TEST_DATABASE_URL). At the start of the
session it is recreated and migrated: first core with the domain-api migrations
(the rag tables have FKs to core), then rag with the rag-api ones (so the
migrations are tested too). It is dropped at the end. Every test starts with empty
tables.

The PostgreSQL server of DATABASE_URL must be running (infra/docker), and the
domain-api project must be next to this one (apps/backend/domain-api) with its
dependencies installed (``uv sync``).
"""

import asyncio
import os
import subprocess
from pathlib import Path

import asyncpg
import pytest
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url

from alembic import command
from app.core import runtime_settings
from app.core.config import settings
from tests.helpers import (
    CoreData,
    alembic_config,
    create_organization,
    create_project,
    create_task,
    insert_returning,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOMAIN_API_ROOT = PROJECT_ROOT.parent / "domain-api"

ADMIN_URL = make_url(settings.database_url)
TEST_URL = (
    make_url(os.environ["TEST_DATABASE_URL"])
    if os.environ.get("TEST_DATABASE_URL")
    else ADMIN_URL.set(database=f"{ADMIN_URL.database}_rag_test")
)
if TEST_URL.database == ADMIN_URL.database:
    raise RuntimeError("The test database must not be the development database")

# Point the app (and Alembic's env.py) to the test database BEFORE the engine is used
settings.database_url = TEST_URL.render_as_string(hide_password=False)

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.core import database  # noqa: E402

# NullPool: connections never outlive the event loop of the test that created them
database.engine = create_async_engine(settings.database_url, poolclass=NullPool)
database.AsyncSessionLocal = async_sessionmaker(database.engine, expire_on_commit=False)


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


def migrate_core() -> None:
    """Run the domain-api migrations (core schema) on the test database."""
    # Without this project's virtualenv, so uv uses the one of domain-api
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=DOMAIN_API_ROOT,
        env={**env, "DATABASE_URL": settings.database_url},
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"domain-api migrations failed:\n{result.stderr}")


@pytest.fixture(scope="session", autouse=True)
def test_database():
    recreate_database(TEST_URL.database)
    migrate_core()
    command.upgrade(alembic_config(), "head")
    yield
    drop_database(TEST_URL.database)


RAG_TABLES = (
    "rag.app_settings, rag.bug_resolution_feedback, rag.bug_resolution_suggestions, rag.project_plan_drafts, rag.chunk_embeddings, rag.chunks, rag.ingestion_jobs, rag.document_versions, "
    "rag.documents, rag.folders"
)
CORE_TABLES = (
    "core.task_events, core.comments, core.time_entries, core.bug_details, core.tasks, "
    "core.workflow_transitions, core.workflow_statuses, core.project_members, "
    "core.projects, core.memberships, core.users, core.organizations"
)


@pytest.fixture
async def db():
    async with database.AsyncSessionLocal() as session:
        await session.execute(text(f"TRUNCATE {RAG_TABLES}, {CORE_TABLES} CASCADE"))
        await session.execute(
            text("UPDATE rag.sync_cursors SET last_seen_at = NULL, last_seen_id = NULL")
        )
        await session.commit()
        # The settings are cached in memory: forget what a previous test left
        runtime_settings.reset()
        yield session
        await session.rollback()


# CORE DATA (written with SQL: rag-api never writes core, domain-api does)


@pytest.fixture
async def core(db) -> CoreData:
    organization_id = await create_organization(db)
    user_id = await insert_returning(
        db,
        "INSERT INTO core.users (email, hashed_password) VALUES ('ana@acme.test', 'x') "
        "RETURNING user_id",
    )
    project_id = await create_project(db, organization_id)
    task_id = await create_task(db, organization_id, project_id)
    comment_id = await insert_returning(
        db,
        "INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body) "
        "VALUES (:organization_id, :project_id, :task_id, :user_id, 'A comment') "
        "RETURNING comment_id",
        organization_id=organization_id,
        project_id=project_id,
        task_id=task_id,
        user_id=user_id,
    )
    await db.commit()
    return CoreData(organization_id, user_id, project_id, task_id, comment_id)
