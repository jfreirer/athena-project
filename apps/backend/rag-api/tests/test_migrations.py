"""The rag migrations go down and up cleanly and match the models."""

from alembic import command
from tests.helpers import alembic_config


def test_downgrade_and_upgrade_again():
    config = alembic_config()
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_models_match_the_migrations():
    # Raises if autogenerate detects differences (only the rag schema is compared)
    command.check(alembic_config())
