from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.storage.local_router import router as local_storage_router
from app.core.upload_limit import UploadSizeLimitMiddleware
from app.modules.assistant.router import router as assistant_router
from app.modules.bug_resolution.router import router as bug_resolution_router
from app.modules.documents.router import router as documents_router
from app.modules.estimates.router import router as estimates_router
from app.modules.assignees.router import router as assignees_router
from app.modules.related.router import router as related_router
from app.modules.estimate_review.router import router as estimate_review_router
from app.modules.mentions.router import router as mentions_router
from app.modules.indexing.router import router as indexing_router
from app.modules.indexing.models import EMBEDDING_DIMENSIONS
from app.modules.planning.router import router as planning_router
from app.modules.search.router import router as search_router
from app.modules.settings.router import router as settings_router


def check_embedding_dimensions() -> None:
    """The configured dimension must match the vector column: otherwise every insert
    of an embedding would fail (or vectors of different sizes would be compared)."""
    if settings.embedding_dimensions != EMBEDDING_DIMENSIONS:
        raise RuntimeError(
            f"EMBEDDING_DIMENSIONS={settings.embedding_dimensions} does not match the "
            f"vector column of rag.chunk_embeddings ({EMBEDDING_DIMENSIONS})"
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    check_embedding_dimensions()
    yield


app = FastAPI(
    title=settings.rag_api_name,
    version=settings.rag_api_version,
    debug=settings.debug,
    lifespan=lifespan,
)

# Rejects too large uploads before reading their body (Content-Length). Added
# before CORS so CORS stays outermost and the 413 keeps its CORS headers
app.add_middleware(UploadSizeLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# GLOBAL CHECKS (public: no data)

@app.get("/health")
def health_check():
    return {"status": "ok"}


# DOMAIN MODULES

app.include_router(documents_router)
app.include_router(search_router)
app.include_router(indexing_router)
app.include_router(settings_router)
app.include_router(assistant_router)
app.include_router(estimates_router)
app.include_router(assignees_router)
app.include_router(related_router)
app.include_router(estimate_review_router)
app.include_router(mentions_router)
app.include_router(bug_resolution_router)
app.include_router(planning_router)


# Signed download links of the local storage (S3 serves its own presigned URLs)
if settings.storage_backend == "local":
    app.include_router(local_storage_router)
