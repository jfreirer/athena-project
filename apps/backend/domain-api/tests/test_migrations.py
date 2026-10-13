"""Data migration of d47e1efb466c (owner -> admin, guest -> member, is_superadmin)."""

import asyncio

import asyncpg
import pytest
from alembic import command

from app.core.config import settings
from conftest import TEST_URL, _asyncpg_dsn, alembic_config, drop_database, recreate_database

BEFORE = "a7a5064ee3bf"
REVISION = "d47e1efb466c"


@pytest.fixture
def migration_database():
    """A separate, empty database: Alembic's env.py reads settings.database_url."""
    url = TEST_URL.set(database=f"{TEST_URL.database}_migrations")
    recreate_database(url.database)
    original = settings.database_url
    settings.database_url = url.render_as_string(hide_password=False)
    try:
        yield _asyncpg_dsn(url)
    finally:
        settings.database_url = original
        drop_database(url.database)


async def _run(dsn: str, *statements: str):
    connection = await asyncpg.connect(dsn)
    try:
        results = []
        for statement in statements:
            results.append(await connection.fetch(statement))
        return results
    finally:
        await connection.close()


def run(dsn: str, *statements: str):
    return asyncio.run(_run(dsn, *statements))


SEED = """
WITH o AS (INSERT INTO core.organizations (name) VALUES ('Org') RETURNING organization_id),
u AS (
    INSERT INTO core.users (email, hashed_password)
    VALUES ('owner@x', 'h'), ('admin@x', 'h'), ('member@x', 'h'), ('guest@x', 'h')
    RETURNING user_id, email
)
INSERT INTO core.memberships (user_id, organization_id, role)
SELECT u.user_id, o.organization_id, split_part(u.email, '@', 1) FROM u, o
"""


def test_upgrade_maps_old_roles_and_downgrade_restores_constraint(migration_database):
    dsn = migration_database
    config = alembic_config()

    command.upgrade(config, BEFORE)
    run(dsn, SEED)  # one membership per old role

    command.upgrade(config, REVISION)
    [rows] = run(
        dsn,
        "SELECT u.email, m.role, u.is_superadmin FROM core.memberships m "
        "JOIN core.users u USING (user_id) ORDER BY u.email",
    )
    assert [tuple(row) for row in rows] == [
        ("admin@x", "admin", False),
        ("guest@x", "member", False),
        ("member@x", "member", False),
        ("owner@x", "admin", False),
    ]
    with pytest.raises(asyncpg.CheckViolationError):
        run(dsn, "UPDATE core.memberships SET role = 'owner'")

    command.downgrade(config, BEFORE)
    run(dsn, "UPDATE core.memberships SET role = 'guest' WHERE role = 'member'")  # allowed again
    [columns] = run(
        dsn,
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'core' AND table_name = 'users' AND column_name = 'is_superadmin'",
    )
    assert columns == []

    command.upgrade(config, "head")
