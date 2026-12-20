"""workflow statuses as codes: drop the workflow tables

The statuses and their transitions are fixed in the code, so they no longer live in tables.
A task stores the code of its status (todo, in_progress, in_review, done) in status_id, which
is no longer a foreign key. Tasks keep the status with the same name as before.

Not reversible: the tables and their rows are gone. Restore a database backup to go back.

Revision ID: 5c1e7a9b3d20
Revises: f3a9d1c2b7e5
Create Date: 2026-11-28 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '5c1e7a9b3d20'
down_revision: Union[str, Sequence[str], None] = 'f3a9d1c2b7e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("ALTER TABLE core.tasks ADD COLUMN status_code varchar(20)")
    op.execute(
        """
        UPDATE core.tasks t
        SET status_code = CASE s.name
            WHEN 'Por hacer' THEN 'todo'
            WHEN 'En curso' THEN 'in_progress'
            WHEN 'En revisión' THEN 'in_review'
            WHEN 'Hecho' THEN 'done'
        END
        FROM core.workflow_statuses s
        WHERE s.status_id = t.status_id
        """
    )
    op.execute("ALTER TABLE core.tasks DROP CONSTRAINT fk_tasks_status")
    op.execute("DROP INDEX core.ix_core_tasks_status_id")
    op.execute("ALTER TABLE core.tasks DROP COLUMN status_id")
    op.execute("ALTER TABLE core.tasks RENAME COLUMN status_code TO status_id")
    # Fails if a task had a status outside the fixed ones: nothing is changed then
    op.execute("ALTER TABLE core.tasks ALTER COLUMN status_id SET NOT NULL")
    op.execute(
        "ALTER TABLE core.tasks ADD CONSTRAINT ck_tasks_status "
        "CHECK (status_id IN ('todo', 'in_progress', 'in_review', 'done'))"
    )
    op.execute("CREATE INDEX ix_core_tasks_status_id ON core.tasks (status_id)")

    op.execute("DROP TABLE core.workflow_transitions")
    op.execute("DROP TABLE core.workflow_statuses")


def downgrade() -> None:
    """Downgrade schema: not possible, the workflow tables were removed. Restore a backup."""
    raise NotImplementedError("The workflow tables cannot be restored; restore a backup")
