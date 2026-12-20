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


# bbf40b34fec3: per-project workflows and bugs

WORKFLOW_BEFORE = "40e8714d147a"
WORKFLOW_REVISION = "bbf40b34fec3"

WORKFLOW_SEED = """
WITH o AS (INSERT INTO core.organizations (name) VALUES ('Org') RETURNING organization_id),
p AS (
    INSERT INTO core.projects (organization_id, key, name, task_counter)
    SELECT organization_id, k, k, 4 FROM o, (VALUES ('AAA'), ('BBB')) AS v (k)
    RETURNING project_id, organization_id, key
)
INSERT INTO core.tasks (organization_id, project_id, number, type, title, status)
SELECT p.organization_id, p.project_id, s.n, 'task', p.key || '-' || s.status, s.status
FROM p, (VALUES (1, 'todo'), (2, 'in_progress'), (3, 'in_review'), (4, 'done')) AS s (n, status)
"""


def test_workflow_migration_maps_statuses_and_downgrade_restores_them(migration_database):
    dsn = migration_database
    config = alembic_config()

    command.upgrade(config, WORKFLOW_BEFORE)
    run(dsn, WORKFLOW_SEED)

    command.upgrade(config, WORKFLOW_REVISION)
    [statuses, transitions, tasks] = run(
        dsn,
        "SELECT p.key, s.name, s.category, s.position, s.is_initial FROM core.workflow_statuses s "
        "JOIN core.projects p USING (project_id) ORDER BY p.key, s.position",
        "SELECT count(*) AS n FROM core.workflow_transitions",
        "SELECT t.title, s.name FROM core.tasks t JOIN core.workflow_statuses s "
        "ON s.status_id = t.status_id AND s.project_id = t.project_id ORDER BY t.title",
    )
    default = [
        ("Por hacer", "todo", 0, True),
        ("En curso", "in_progress", 1, False),
        ("En revisión", "in_progress", 2, False),
        ("Hecho", "done", 3, False),
    ]
    assert [tuple(row) for row in statuses] == [("AAA", *s) for s in default] + [
        ("BBB", *s) for s in default
    ]
    assert transitions[0]["n"] == 2 * 12  # every status to every other one, per project
    assert [tuple(row) for row in tasks][:4] == [
        ("AAA-done", "Hecho"),
        ("AAA-in_progress", "En curso"),
        ("AAA-in_review", "En revisión"),
        ("AAA-todo", "Por hacer"),
    ]

    # A bug and its details, then back
    run(
        dsn,
        "UPDATE core.tasks SET type = 'bug' WHERE title = 'AAA-todo'",
        "INSERT INTO core.bug_details (task_id, organization_id, severity) "
        "SELECT task_id, organization_id, 'major' FROM core.tasks WHERE title = 'AAA-todo'",
    )
    command.downgrade(config, WORKFLOW_BEFORE)
    [tasks] = run(dsn, "SELECT title, status, type FROM core.tasks WHERE title LIKE 'AAA-%' ORDER BY title")
    assert [tuple(row) for row in tasks] == [
        ("AAA-done", "done", "task"),
        ("AAA-in_progress", "in_progress", "task"),
        ("AAA-in_review", "in_review", "task"),
        ("AAA-todo", "todo", "task"),
    ]

    command.upgrade(config, "head")


# f3a9d1c2b7e5: one fixed workflow for every project

GLOBAL_BEFORE = "e7b2c9d1a4f8"
GLOBAL_REVISION = "f3a9d1c2b7e5"

GLOBAL_STATUS_IDS = {
    "todo": "00000000-0000-0000-0000-000000000001",
    "in_progress": "00000000-0000-0000-0000-000000000002",
    "review": "00000000-0000-0000-0000-000000000003",
    "done": "00000000-0000-0000-0000-000000000004",
    "qa": "00000000-0000-0000-0000-000000000005",
    "cancelled": "00000000-0000-0000-0000-000000000006",
}

GLOBAL_SEED_STATEMENTS = [
    """
    WITH o AS (INSERT INTO core.organizations (name) VALUES ('Org') RETURNING organization_id),
    u AS (INSERT INTO core.users (email, hashed_password) VALUES ('a@x', 'h') RETURNING user_id)
    INSERT INTO core.projects (project_id, organization_id, key, name, task_counter, created_by, updated_by)
    SELECT '00000000-0000-0000-0000-00000000aaaa', o.organization_id, 'AAA', 'AAA', 6, u.user_id, u.user_id
    FROM o, u
    """,
    """
    INSERT INTO core.workflow_statuses (status_id, organization_id, project_id, name, category, position, is_initial)
    SELECT v.id::uuid, p.organization_id, p.project_id, v.name, v.category, v.position, v.is_initial
    FROM core.projects p, (VALUES
        ('00000000-0000-0000-0000-000000000001', 'Por hacer', 'todo', 0, true),
        ('00000000-0000-0000-0000-000000000002', 'En curso', 'in_progress', 1, false),
        ('00000000-0000-0000-0000-000000000003', 'En revisión', 'todo', 2, false),
        ('00000000-0000-0000-0000-000000000004', 'Hecho', 'done', 3, false),
        ('00000000-0000-0000-0000-000000000005', 'Revisión QA', 'in_progress', 4, false),
        ('00000000-0000-0000-0000-000000000006', 'Cancelada', 'done', 5, false),
        ('00000000-0000-0000-0000-000000000007', 'Bloqueada', 'in_progress', 6, false)
    ) AS v (id, name, category, position, is_initial)
    """,
    """
    INSERT INTO core.tasks (organization_id, project_id, number, type, title, status_id,
                            priority, created_by, updated_by)
    SELECT p.organization_id, p.project_id, v.n, 'task', v.title, v.status::uuid,
           'medium', p.created_by, p.created_by
    FROM core.projects p, (VALUES
        (1, 'in QA', '00000000-0000-0000-0000-000000000005'),
        (2, 'in review', '00000000-0000-0000-0000-000000000003'),
        (3, 'cancelled', '00000000-0000-0000-0000-000000000006'),
        (4, 'done', '00000000-0000-0000-0000-000000000004')
    ) AS v (n, title, status)
    """,
]


def test_global_workflow_maps_tasks_to_the_fixed_statuses(migration_database):
    dsn = migration_database
    config = alembic_config()

    command.upgrade(config, GLOBAL_BEFORE)
    run(dsn, *GLOBAL_SEED_STATEMENTS)

    command.upgrade(config, GLOBAL_REVISION)
    [statuses, transitions, tasks] = run(
        dsn,
        "SELECT name, category, position, is_initial FROM core.workflow_statuses ORDER BY position",
        "SELECT count(*) AS n FROM core.workflow_transitions",
        "SELECT t.title, s.name FROM core.tasks t JOIN core.workflow_statuses s "
        "ON s.status_id = t.status_id ORDER BY t.number",
    )
    assert [tuple(row) for row in statuses] == [
        ("Por hacer", "todo", 0, True),
        ("En curso", "in_progress", 1, False),
        ("En revisión", "in_progress", 2, False),
        ("Hecho", "done", 3, False),
    ]
    assert transitions[0]["n"] == 12  # every status to every other one
    # Same name and category keeps the status; otherwise the default of the category
    assert [tuple(row) for row in tasks] == [
        ("in QA", "En curso"),
        ("in review", "Por hacer"),
        ("cancelled", "Hecho"),
        ("done", "Hecho"),
    ]
    # Not reversible: the custom statuses are gone
    with pytest.raises(NotImplementedError):
        command.downgrade(config, GLOBAL_BEFORE)


# 5c1e7a9b3d20: the statuses are codes, the workflow tables are gone

CODES_REVISION = "5c1e7a9b3d20"


def test_status_codes_replace_the_workflow_tables(migration_database):
    dsn = migration_database
    config = alembic_config()

    command.upgrade(config, GLOBAL_BEFORE)
    run(dsn, *GLOBAL_SEED_STATEMENTS)

    command.upgrade(config, CODES_REVISION)
    [tasks, tables] = run(
        dsn,
        "SELECT title, status_id FROM core.tasks ORDER BY number",
        "SELECT to_regclass('core.workflow_statuses')::text AS statuses, "
        "to_regclass('core.workflow_transitions')::text AS transitions",
    )
    assert [tuple(row) for row in tasks] == [
        ("in QA", "in_progress"),
        ("in review", "todo"),
        ("cancelled", "done"),
        ("done", "done"),
    ]
    assert tuple(tables[0]) == (None, None)
    with pytest.raises(asyncpg.CheckViolationError):
        run(dsn, "UPDATE core.tasks SET status_id = 'qa' WHERE number = 1")
    # Not reversible: the workflow tables are gone
    with pytest.raises(NotImplementedError):
        command.downgrade(config, GLOBAL_BEFORE)
