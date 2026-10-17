"""add workflows and bug details

Per-project workflows, and bugs as a new work item type with their own data.

- core.workflow_statuses: the statuses of each project (name unique per project,
  case-insensitive), with a category (todo / in_progress / done) that gives them
  meaning, a position (board order) and exactly one initial status (partial
  unique index; "at least one" is kept by the API).
- core.workflow_transitions: allowed changes (from -> to) between statuses of the
  same project (composite FKs). Deleting a status removes its transitions.
- core.tasks.status (fixed VARCHAR) is replaced by status_id, a composite FK
  (status_id, project_id) to the project's statuses. NO ACTION (not RESTRICT): a
  status in use cannot be deleted, but deleting a project still cascades to both
  its tasks and its statuses in the same statement.
- core.tasks.type accepts 'bug' (like a task: optionally in an epic, may have
  subtasks). Subtasks may belong to a task or a bug.
- core.bug_details: 1:1 with bug tasks (severity, steps to reproduce,
  environment, affected version). Its FK (task_id, task_type, organization_id)
  -> tasks(task_id, type, organization_id) with task_type CHECKed to 'bug' makes
  the database reject details for other types; deleting the bug deletes them.

Data migration: every existing project gets the default workflow (Por hacer
[initial], En curso, En revisión, Hecho), with every transition allowed, so
nothing changes for existing projects. Each task gets the status that
corresponds to its old one (todo, in_progress, in_review, done).

Downgrade is lossy: statuses go back to the four fixed values by category
(statuses named 'En revisión' -> in_review), custom statuses and transitions
are lost, bugs become tasks and their details are dropped.

Revision ID: bbf40b34fec3
Revises: 40e8714d147a
Create Date: 2026-10-14 23:52:11.191999

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'bbf40b34fec3'
down_revision: Union[str, Sequence[str], None] = '40e8714d147a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (old tasks.status, name, category, position). Same as DEFAULT_STATUSES in the app
DEFAULT_STATUSES = """
    VALUES
        ('todo', 'Por hacer', 'todo', 0),
        ('in_progress', 'En curso', 'in_progress', 1),
        ('in_review', 'En revisión', 'in_progress', 2),
        ('done', 'Hecho', 'done', 3)
"""


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Workflows
    op.create_table('workflow_statuses',
    sa.Column('status_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('project_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.Column('category', sa.String(length=20), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('is_initial', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("category IN ('todo', 'in_progress', 'done')", name='ck_workflow_statuses_category'),
    sa.CheckConstraint('position >= 0', name='ck_workflow_statuses_position'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_workflow_statuses_project_organization', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('status_id'),
    sa.UniqueConstraint('status_id', 'project_id', name='uq_workflow_statuses_status_project'),
    schema='core'
    )
    op.create_index(op.f('ix_core_workflow_statuses_organization_id'), 'workflow_statuses', ['organization_id'], unique=False, schema='core')
    op.create_index('ix_core_workflow_statuses_project_position', 'workflow_statuses', ['project_id', 'position'], unique=False, schema='core')
    op.create_index('uq_workflow_statuses_project_initial', 'workflow_statuses', ['project_id'], unique=True, schema='core', postgresql_where=sa.text('is_initial'))
    op.create_index('uq_workflow_statuses_project_name', 'workflow_statuses', ['project_id', sa.literal_column('lower(name)')], unique=True, schema='core')
    op.create_table('workflow_transitions',
    sa.Column('transition_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('project_id', sa.UUID(), nullable=False),
    sa.Column('from_status_id', sa.UUID(), nullable=False),
    sa.Column('to_status_id', sa.UUID(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('from_status_id <> to_status_id', name='ck_workflow_transitions_not_same'),
    sa.ForeignKeyConstraint(['from_status_id', 'project_id'], ['core.workflow_statuses.status_id', 'core.workflow_statuses.project_id'], name='fk_workflow_transitions_from_status', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_workflow_transitions_project_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['to_status_id', 'project_id'], ['core.workflow_statuses.status_id', 'core.workflow_statuses.project_id'], name='fk_workflow_transitions_to_status', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('transition_id'),
    sa.UniqueConstraint('from_status_id', 'to_status_id', name='uq_workflow_transitions_from_to'),
    schema='core'
    )
    op.create_index(op.f('ix_core_workflow_transitions_organization_id'), 'workflow_transitions', ['organization_id'], unique=False, schema='core')
    op.create_index('ix_core_workflow_transitions_project_id', 'workflow_transitions', ['project_id'], unique=False, schema='core')
    op.create_index('ix_core_workflow_transitions_to_status_id', 'workflow_transitions', ['to_status_id'], unique=False, schema='core')

    # 2. Default workflow for the existing projects: every transition allowed
    op.execute(f"""
        INSERT INTO core.workflow_statuses (organization_id, project_id, name, category, position, is_initial)
        SELECT p.organization_id, p.project_id, s.name, s.category, s.position, s.position = 0
        FROM core.projects p CROSS JOIN ({DEFAULT_STATUSES}) AS s (old_status, name, category, position)
    """)
    op.execute("""
        INSERT INTO core.workflow_transitions (organization_id, project_id, from_status_id, to_status_id)
        SELECT a.organization_id, a.project_id, a.status_id, b.status_id
        FROM core.workflow_statuses a
        JOIN core.workflow_statuses b ON b.project_id = a.project_id AND b.status_id <> a.status_id
    """)

    # 3. tasks.status -> tasks.status_id
    op.add_column('tasks', sa.Column('status_id', sa.UUID(), nullable=True), schema='core')
    op.execute(f"""
        UPDATE core.tasks t
        SET status_id = ws.status_id
        FROM ({DEFAULT_STATUSES}) AS s (old_status, name, category, position)
        JOIN core.workflow_statuses ws ON ws.name = s.name
        WHERE ws.project_id = t.project_id AND s.old_status = t.status
    """)
    op.alter_column('tasks', 'status_id', nullable=False, schema='core')
    op.create_foreign_key('fk_tasks_status_project', 'tasks', 'workflow_statuses', ['status_id', 'project_id'], ['status_id', 'project_id'], source_schema='core', referent_schema='core')
    op.create_index('ix_core_tasks_status_id', 'tasks', ['status_id'], unique=False, schema='core')
    op.drop_column('tasks', 'status', schema='core')  # also drops ck_tasks_status

    # 4. Bugs
    op.drop_constraint('ck_tasks_type', 'tasks', schema='core', type_='check')
    op.create_check_constraint('ck_tasks_type', 'tasks', "type IN ('epic', 'task', 'bug', 'subtask')", schema='core')
    op.drop_constraint('ck_tasks_parent', 'tasks', schema='core', type_='check')
    op.create_check_constraint(
        'ck_tasks_parent',
        'tasks',
        "(type = 'epic' AND parent_id IS NULL) OR type IN ('task', 'bug')"
        " OR (type = 'subtask' AND parent_id IS NOT NULL)",
        schema='core',
    )
    op.create_unique_constraint('uq_tasks_task_type_organization', 'tasks', ['task_id', 'type', 'organization_id'], schema='core')
    op.create_table('bug_details',
    sa.Column('task_id', sa.UUID(), nullable=False),
    sa.Column('task_type', sa.String(length=20), server_default='bug', nullable=False),
    sa.Column('severity', sa.String(length=20), nullable=False),
    sa.Column('steps_to_reproduce', sa.Text(), nullable=True),
    sa.Column('environment', sa.String(length=255), nullable=True),
    sa.Column('affected_version', sa.String(length=50), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("task_type = 'bug'", name='ck_bug_details_task_type'),
    sa.CheckConstraint("severity IN ('blocker', 'critical', 'major', 'minor', 'trivial')", name='ck_bug_details_severity'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['task_id', 'task_type', 'organization_id'], ['core.tasks.task_id', 'core.tasks.type', 'core.tasks.organization_id'], name='fk_bug_details_task', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('task_id'),
    schema='core'
    )
    op.create_index(op.f('ix_core_bug_details_organization_id'), 'bug_details', ['organization_id'], unique=False, schema='core')


def downgrade() -> None:
    """Downgrade schema."""
    # 4. Bugs become tasks (their details are lost)
    op.drop_index(op.f('ix_core_bug_details_organization_id'), table_name='bug_details', schema='core')
    op.drop_table('bug_details', schema='core')
    op.drop_constraint('uq_tasks_task_type_organization', 'tasks', schema='core', type_='unique')
    op.execute("UPDATE core.tasks SET type = 'task' WHERE type = 'bug'")
    op.drop_constraint('ck_tasks_parent', 'tasks', schema='core', type_='check')
    op.create_check_constraint(
        'ck_tasks_parent',
        'tasks',
        "(type = 'epic' AND parent_id IS NULL) OR type = 'task'"
        " OR (type = 'subtask' AND parent_id IS NOT NULL)",
        schema='core',
    )
    op.drop_constraint('ck_tasks_type', 'tasks', schema='core', type_='check')
    op.create_check_constraint('ck_tasks_type', 'tasks', "type IN ('epic', 'task', 'subtask')", schema='core')

    # 3. tasks.status_id -> tasks.status, by category
    op.add_column('tasks', sa.Column('status', sa.String(length=20), server_default='todo', nullable=False), schema='core')
    op.execute("""
        UPDATE core.tasks t
        SET status = CASE
            WHEN ws.category = 'in_progress' AND ws.name = 'En revisión' THEN 'in_review'
            ELSE ws.category
        END
        FROM core.workflow_statuses ws
        WHERE ws.status_id = t.status_id
    """)
    op.create_check_constraint('ck_tasks_status', 'tasks', "status IN ('todo', 'in_progress', 'in_review', 'done')", schema='core')
    op.drop_index('ix_core_tasks_status_id', table_name='tasks', schema='core')
    op.drop_constraint('fk_tasks_status_project', 'tasks', schema='core', type_='foreignkey')
    op.drop_column('tasks', 'status_id', schema='core')

    # 1-2. Workflows
    op.drop_index('ix_core_workflow_transitions_to_status_id', table_name='workflow_transitions', schema='core')
    op.drop_index('ix_core_workflow_transitions_project_id', table_name='workflow_transitions', schema='core')
    op.drop_index(op.f('ix_core_workflow_transitions_organization_id'), table_name='workflow_transitions', schema='core')
    op.drop_table('workflow_transitions', schema='core')
    op.drop_index('uq_workflow_statuses_project_name', table_name='workflow_statuses', schema='core')
    op.drop_index('uq_workflow_statuses_project_initial', table_name='workflow_statuses', schema='core', postgresql_where=sa.text('is_initial'))
    op.drop_index('ix_core_workflow_statuses_project_position', table_name='workflow_statuses', schema='core')
    op.drop_index(op.f('ix_core_workflow_statuses_organization_id'), table_name='workflow_statuses', schema='core')
    op.drop_table('workflow_statuses', schema='core')
