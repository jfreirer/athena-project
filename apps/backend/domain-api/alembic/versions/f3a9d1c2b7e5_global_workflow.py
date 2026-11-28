"""global workflow: one set of statuses and transitions for every project

Every project shares the same statuses (Por hacer, En curso, En revisión, Hecho) and transitions. Tasks in a
custom status move to the status of the same category: the one with the same name when
it exists in that category, otherwise the default status of the category. The custom
statuses and their transitions are removed.

Not reversible: the custom statuses are gone. Restore a database backup to go back.

Revision ID: f3a9d1c2b7e5
Revises: e7b2c9d1a4f8
Create Date: 2026-11-28 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'f3a9d1c2b7e5'
down_revision: Union[str, Sequence[str], None] = 'e7b2c9d1a4f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        CREATE TEMP TABLE tmp_canonical (
            status_id uuid NOT NULL DEFAULT uuidv7(),
            name varchar(50) NOT NULL,
            category varchar(20) NOT NULL,
            position integer NOT NULL,
            is_initial boolean NOT NULL
        )
        """
    )
    op.execute(
        """
        INSERT INTO tmp_canonical (name, category, position, is_initial) VALUES
            ('Por hacer', 'todo', 0, true),
            ('En curso', 'in_progress', 1, false),
            ('En revisión', 'in_progress', 2, false),
            ('Hecho', 'done', 3, false)
        """
    )
    op.execute(
        """
        CREATE TEMP TABLE tmp_status_map AS
        SELECT s.status_id AS old_status_id,
               COALESCE(
                   (SELECT c.status_id FROM tmp_canonical c
                    WHERE lower(c.name) = lower(s.name) AND c.category = s.category),
                   (SELECT c.status_id FROM tmp_canonical c
                    WHERE c.name = CASE s.category
                                       WHEN 'todo' THEN 'Por hacer'
                                       WHEN 'in_progress' THEN 'En curso'
                                       ELSE 'Hecho'
                                   END)
               ) AS new_status_id
        FROM core.workflow_statuses s
        """
    )
    # The composite FK points to the per-project statuses: drop it while tasks move
    op.execute("ALTER TABLE core.tasks DROP CONSTRAINT fk_tasks_status_project")
    op.execute(
        """
        UPDATE core.tasks t
        SET status_id = m.new_status_id
        FROM tmp_status_map m
        WHERE t.status_id = m.old_status_id
        """
    )
    op.execute("DROP TABLE core.workflow_transitions")
    op.execute("DROP TABLE core.workflow_statuses")

    op.execute(
        """
        CREATE TABLE core.workflow_statuses (
            status_id uuid NOT NULL DEFAULT uuidv7(),
            name varchar(50) NOT NULL,
            category varchar(20) NOT NULL,
            position integer NOT NULL,
            is_initial boolean NOT NULL DEFAULT false,
            created_at timestamp with time zone NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at timestamp with time zone NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT workflow_statuses_pkey PRIMARY KEY (status_id),
            CONSTRAINT ck_workflow_statuses_category
                CHECK (category IN ('todo', 'in_progress', 'done')),
            CONSTRAINT ck_workflow_statuses_position CHECK (position >= 0)
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_workflow_statuses_initial "
        "ON core.workflow_statuses (is_initial) WHERE is_initial"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_workflow_statuses_name ON core.workflow_statuses (lower(name))"
    )
    op.execute(
        """
        INSERT INTO core.workflow_statuses (status_id, name, category, position, is_initial)
        SELECT status_id, name, category, position, is_initial FROM tmp_canonical
        """
    )

    op.execute(
        """
        CREATE TABLE core.workflow_transitions (
            transition_id uuid NOT NULL DEFAULT uuidv7(),
            from_status_id uuid NOT NULL,
            to_status_id uuid NOT NULL,
            created_at timestamp with time zone NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT workflow_transitions_pkey PRIMARY KEY (transition_id),
            CONSTRAINT fk_workflow_transitions_from_status FOREIGN KEY (from_status_id)
                REFERENCES core.workflow_statuses (status_id) ON DELETE CASCADE,
            CONSTRAINT fk_workflow_transitions_to_status FOREIGN KEY (to_status_id)
                REFERENCES core.workflow_statuses (status_id) ON DELETE CASCADE,
            CONSTRAINT uq_workflow_transitions_from_to UNIQUE (from_status_id, to_status_id),
            CONSTRAINT ck_workflow_transitions_not_same CHECK (from_status_id <> to_status_id)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_core_workflow_transitions_to_status_id "
        "ON core.workflow_transitions (to_status_id)"
    )
    op.execute(
        """
        INSERT INTO core.workflow_transitions (from_status_id, to_status_id)
        SELECT a.status_id, b.status_id
        FROM tmp_canonical a JOIN tmp_canonical b ON a.status_id <> b.status_id
        """
    )

    op.execute(
        """
        ALTER TABLE core.tasks
        ADD CONSTRAINT fk_tasks_status FOREIGN KEY (status_id)
            REFERENCES core.workflow_statuses (status_id)
        """
    )
    op.execute("DROP TABLE tmp_status_map")
    op.execute("DROP TABLE tmp_canonical")


def downgrade() -> None:
    """Downgrade schema: not possible, the custom statuses were removed. Restore a backup."""
    raise NotImplementedError("The global workflow migration cannot be reverted; restore a backup")
