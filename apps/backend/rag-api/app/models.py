"""Registry of every model, imported by Alembic (alembic/env.py) for autogenerate.

The core tables referenced by FKs are declared in app.core.external_tables; they
are never migrated from rag-api.
"""

from app.core import external_tables  # noqa: F401
from app.modules.bug_resolution.models import (
    BugResolutionFeedback,
    BugResolutionSuggestion,
)
from app.modules.documents.models import Document, DocumentVersion, Folder
from app.modules.indexing.models import (
    Chunk,
    ChunkEmbedding,
    IndexExclusion,
    IngestionJob,
    SyncCursor,
)
from app.modules.planning.models import ProjectPlanDraft
from app.modules.settings.models import AppSetting

__all__ = [
    "AppSetting",
    "BugResolutionFeedback",
    "BugResolutionSuggestion",
    "Chunk",
    "ChunkEmbedding",
    "Document",
    "DocumentVersion",
    "Folder",
    "IndexExclusion",
    "IngestionJob",
    "ProjectPlanDraft",
    "SyncCursor",
]
