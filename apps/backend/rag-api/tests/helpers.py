"""Helpers shared by the tests (kept out of conftest.py, which pytest imports as a
plugin: importing it again from a test module would run its setup twice)."""

import uuid
from dataclasses import dataclass
from pathlib import Path

from alembic.config import Config
from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def alembic_config() -> Config:
    return Config(str(PROJECT_ROOT / "alembic.ini"))


# CORE DATA (written with SQL: rag-api never writes core, domain-api does)


@dataclass(frozen=True)
class CoreData:
    organization_id: uuid.UUID
    user_id: uuid.UUID
    project_id: uuid.UUID
    task_id: uuid.UUID
    comment_id: uuid.UUID


async def insert_returning(session, sql: str, **params) -> uuid.UUID:
    return (await session.execute(text(sql), params)).scalar_one()


async def create_organization(session, name: str = "Acme") -> uuid.UUID:
    return await insert_returning(
        session,
        "INSERT INTO core.organizations (name) VALUES (:name) RETURNING organization_id",
        name=name,
    )


async def create_project(session, organization_id, key: str = "ATH") -> uuid.UUID:
    return await insert_returning(
        session,
        "INSERT INTO core.projects (organization_id, key, name) "
        "VALUES (:organization_id, :key, :key) RETURNING project_id",
        organization_id=organization_id,
        key=key,
    )


async def create_task(session, organization_id, project_id, number: int = 1) -> uuid.UUID:
    status_id = await insert_returning(
        session,
        "INSERT INTO core.workflow_statuses "
        "(organization_id, project_id, name, category, position, is_initial) "
        "VALUES (:organization_id, :project_id, :name, 'todo', :number, :initial) "
        "RETURNING status_id",
        organization_id=organization_id,
        project_id=project_id,
        name=f"Status {number}",
        number=number,
        initial=number == 1,
    )
    return await insert_returning(
        session,
        "INSERT INTO core.tasks (organization_id, project_id, number, type, title, status_id) "
        "VALUES (:organization_id, :project_id, :number, 'task', 'A task', :status_id) "
        "RETURNING task_id",
        organization_id=organization_id,
        project_id=project_id,
        number=number,
        status_id=status_id,
    )


async def create_user(
    session, email: str, *, disabled: bool = False, is_superadmin: bool = False
) -> uuid.UUID:
    return await insert_returning(
        session,
        "INSERT INTO core.users (email, hashed_password, disabled, is_superadmin) "
        "VALUES (:email, 'x', :disabled, :is_superadmin) RETURNING user_id",
        email=email,
        disabled=disabled,
        is_superadmin=is_superadmin,
    )


async def add_membership(session, user_id, organization_id, role: str) -> None:
    await session.execute(
        text(
            "INSERT INTO core.memberships (user_id, organization_id, role) "
            "VALUES (:user_id, :organization_id, :role)"
        ),
        {"user_id": user_id, "organization_id": organization_id, "role": role},
    )


async def add_project_member(session, project_id, user_id, organization_id, role: str) -> None:
    await session.execute(
        text(
            "INSERT INTO core.project_members (project_id, user_id, organization_id, role) "
            "VALUES (:project_id, :user_id, :organization_id, :role)"
        ),
        {
            "project_id": project_id,
            "user_id": user_id,
            "organization_id": organization_id,
            "role": role,
        },
    )


def auth_headers(user_id, organization_id=None) -> dict[str, str]:
    """Headers of a request by ``user_id`` (a token like the ones of domain-api)."""
    from datetime import UTC, datetime, timedelta

    import jwt

    from app.core.config import settings

    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=5)},
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    headers = {"Authorization": f"Bearer {token}"}
    if organization_id is not None:
        headers["X-Organization-Id"] = str(organization_id)
    return headers


async def index_chunk(
    session,
    *,
    organization_id,
    source_type: str,
    content: str,
    vector: list[float],
    project_id=None,
    task_id=None,
    comment_id=None,
    document_id=None,
    document_version_id=None,
    metadata: dict | None = None,
    chunk_index: int = 0,
    embedding_model: str = "gemini-embedding-001@768",
) -> uuid.UUID:
    """Inserts a chunk with its vector directly (no worker, no embeddings model)."""
    import hashlib
    import json

    chunk_id = await insert_returning(
        session,
        "INSERT INTO rag.chunks (organization_id, source_type, document_id, document_version_id,"
        " project_id, task_id, comment_id, chunk_index, content, token_count, content_hash,"
        " metadata) VALUES (:organization_id, :source_type, :document_id, :document_version_id,"
        " :project_id, :task_id, :comment_id, :chunk_index, :content, 1, :hash,"
        " CAST(:metadata AS jsonb)) RETURNING chunk_id",
        organization_id=organization_id,
        source_type=source_type,
        document_id=document_id,
        document_version_id=document_version_id,
        project_id=project_id,
        task_id=task_id,
        comment_id=comment_id,
        chunk_index=chunk_index,
        content=content,
        hash=hashlib.sha256(f"{content}{chunk_index}".encode()).hexdigest(),
        metadata=json.dumps(metadata or {}),
    )
    await session.execute(
        text(
            "INSERT INTO rag.chunk_embeddings (chunk_id, organization_id, source_type, project_id,"
            " task_id, document_id, comment_id, embedding_model, embedding) VALUES (:chunk_id,"
            " :organization_id, :source_type, :project_id, :task_id, :document_id, :comment_id,"
            " :model, CAST(:vector AS vector))"
        ),
        {
            "chunk_id": chunk_id,
            "organization_id": organization_id,
            "source_type": source_type,
            "project_id": project_id,
            "task_id": task_id,
            "document_id": document_id,
            "comment_id": comment_id,
            "model": embedding_model,
            "vector": str(vector),
        },
    )
    return chunk_id
