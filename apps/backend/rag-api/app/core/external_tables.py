"""Tables of the core schema (owned and migrated by domain-api) used by rag-api.

Declared on the same metadata as the rag models so SQLAlchemy can resolve the FKs
from rag to core, and so rag-api can read them (authentication, permissions and
synchronization of the index). Only the columns that rag-api uses are declared.

rag-api never writes these tables and its migrations never touch them: they are
marked with ``info={"external": True}`` and Alembic only processes the rag schema
(see alembic/env.py). If domain-api changes one of these columns, update it here.
"""

from sqlalchemy import Boolean, Column, Integer, String, Table, Text
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID

from app.core.database import Base

CORE_SCHEMA = "core"
EXTERNAL = {"external": True}

organizations = Table(
    "organizations",
    Base.metadata,
    Column("organization_id", UUID(as_uuid=True), primary_key=True),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

users = Table(
    "users",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), primary_key=True),
    Column("email", String(255), nullable=False),
    Column("full_name", String(255)),
    Column("disabled", Boolean, nullable=False),
    Column("is_superadmin", Boolean, nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

memberships = Table(
    "memberships",
    Base.metadata,
    Column("membership_id", UUID(as_uuid=True), primary_key=True),
    Column("user_id", UUID(as_uuid=True), nullable=False),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    # admin | member
    Column("role", String(20), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

projects = Table(
    "projects",
    Base.metadata,
    Column("project_id", UUID(as_uuid=True), primary_key=True),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    Column("key", String(10), nullable=False),
    Column("name", String(100), nullable=False),
    Column("description", String(2000)),
    Column("updated_at", TIMESTAMP(timezone=True), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

project_members = Table(
    "project_members",
    Base.metadata,
    Column("project_member_id", UUID(as_uuid=True), primary_key=True),
    Column("project_id", UUID(as_uuid=True), nullable=False),
    Column("user_id", UUID(as_uuid=True), nullable=False),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    # admin | member | viewer
    Column("role", String(20), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

tasks = Table(
    "tasks",
    Base.metadata,
    Column("task_id", UUID(as_uuid=True), primary_key=True),
    Column("project_id", UUID(as_uuid=True), nullable=False),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    Column("number", Integer, nullable=False),
    # epic | task | bug | subtask
    Column("type", String(20), nullable=False),
    Column("title", String(255), nullable=False),
    Column("description", Text),
    Column("updated_at", TIMESTAMP(timezone=True), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

comments = Table(
    "comments",
    Base.metadata,
    Column("comment_id", UUID(as_uuid=True), primary_key=True),
    Column("project_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True)),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    Column("author_id", UUID(as_uuid=True), nullable=False),
    Column("body", Text, nullable=False),
    Column("updated_at", TIMESTAMP(timezone=True), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

bug_details = Table(
    "bug_details",
    Base.metadata,
    Column("task_id", UUID(as_uuid=True), primary_key=True),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    Column("severity", String(20), nullable=False),
    Column("steps_to_reproduce", Text),
    Column("environment", String(255)),
    Column("affected_version", String(50)),
    # How the bug was resolved (fixed, duplicate, cannot_reproduce, wont_fix, works_as_designed)
    Column("resolution", String(20)),
    Column("root_cause", Text),
    Column("resolution_summary", Text),
    Column("fixed_in_version", String(50)),
    Column("updated_at", TIMESTAMP(timezone=True), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)

task_events = Table(
    "task_events",
    Base.metadata,
    Column("event_id", UUID(as_uuid=True), primary_key=True),
    Column("organization_id", UUID(as_uuid=True), nullable=False),
    Column("project_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("actor_id", UUID(as_uuid=True), nullable=False),
    # created | field_changed | bug_changed
    Column("kind", String(20), nullable=False),
    Column("data", JSONB, nullable=False),
    Column("created_at", TIMESTAMP(timezone=True), nullable=False),
    schema=CORE_SCHEMA,
    info=EXTERNAL,
)
