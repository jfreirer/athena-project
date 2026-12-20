"""Alembic environment of rag-api.

rag-api shares the database with domain-api but only owns the ``rag`` schema:

- The version table is ``rag.alembic_version`` (domain-api uses its own), so both
  migration chains are independent.
- Autogenerate only reflects and compares the ``rag`` schema. The core tables
  declared in app.core.external_tables (needed to resolve FKs) are never created,
  altered or dropped from here.
- The rag migrations depend on core being migrated first (FKs to core tables):
  run ``alembic upgrade head`` in domain-api before running it here.
"""

import sys
from logging.config import fileConfig
from pathlib import Path

from pgvector.sqlalchemy import Vector
from sqlalchemy import pool, text
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Make the rag-api project root (parent of this alembic/ dir) importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings  # noqa: E402
from app.core.database import Base  # noqa: E402
from app.core.models import RAG_SCHEMA  # noqa: E402
from app.models import *  # noqa: E402, F403

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def include_name(name, type_, parent_names) -> bool:
    """Only reflect the rag schema (never core, public or others)."""
    if type_ == "schema":
        return name == RAG_SCHEMA
    return True


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    """Skip the core tables declared in app.core.external_tables."""
    if type_ == "table":
        return obj.schema == RAG_SCHEMA and not obj.info.get("external", False)
    return True


CONFIGURE_OPTIONS = {
    "target_metadata": target_metadata,
    "include_schemas": True,
    "include_name": include_name,
    "include_object": include_object,
    "version_table_schema": RAG_SCHEMA,
}


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (emit SQL without a database)."""
    context.configure(
        url=settings.database_url,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        **CONFIGURE_OPTIONS,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    # The version table lives in the rag schema, so the schema must exist before
    # Alembic creates it (the first migration also creates it, idempotently)
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {RAG_SCHEMA}"))
    connection.commit()

    # Reflect pgvector columns as Vector (not NullType) when comparing
    connection.dialect.ischema_names["vector"] = Vector

    context.configure(connection=connection, **CONFIGURE_OPTIONS)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations using an async engine (asyncpg)."""
    connectable = async_engine_from_config(
        {"sqlalchemy.url": settings.database_url},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    import asyncio

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
