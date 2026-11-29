from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    rag_api_host: str = ""
    rag_api_port: int = 0
    rag_api_name: str = ""
    rag_api_version: str = ""
    debug: bool = False
    database_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Authentication: validates the JWTs issued by domain-api, so the secret key and
    # the algorithm must be the same as there (JWT_SECRET_KEY, JWT_ALGORITHM)
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_algorithm: str = "HS256"

    # Calls to the internal endpoints of domain-api (/internal/*). The token must be
    # the same as INTERNAL_API_TOKEN in domain-api
    domain_api_url: str = "http://127.0.0.1:8000"
    internal_api_token: SecretStr | None = None
    domain_api_timeout_seconds: float = 5.0

    # Embeddings (Gemini API, paid plan: on the free tier Google may use the data sent)
    google_api_key: SecretStr | None = None
    embedding_model: str = "gemini-embedding-001"
    # Must match the vector column (see app.modules.indexing.models.EMBEDDING_DIMENSIONS);
    # checked when the app starts
    embedding_dimensions: int = 768
    # Texts per embeddings request and max tokens per text: depend on the Gemini plan
    embedding_batch_size: int = 100
    embedding_max_input_tokens: int = 2048

    # Storage of the document files (see docs/rag/storage-plan.md):
    # s3 (Garage in development, a managed service in production) or local (tests)
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_path: Path = Path("data/storage")
    # Public URL of rag-api, used by the local backend to build its download links
    rag_api_public_url: str = "http://127.0.0.1:8001"
    s3_endpoint_url: str | None = None  # empty on AWS
    # Endpoint used in the presigned URLs when the browser reaches the storage at
    # another address than rag-api (e.g. rag-api inside Docker)
    s3_public_endpoint_url: str | None = None
    s3_region: str = "garage"
    s3_bucket: str = "athena-documents"
    s3_access_key_id: str | None = None
    s3_secret_access_key: SecretStr | None = None
    # Path-style URLs (endpoint/bucket/key): required by Garage
    s3_force_path_style: bool = True
    storage_max_upload_bytes: int = 50 * 1024 * 1024
    storage_allowed_mime_types: list[str] = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "text/markdown",
        "text/plain",
        "text/csv",
    ]
    storage_presign_ttl_seconds: int = 300
    # Orphan collector: how often it runs and how old an unreferenced object must be
    storage_gc_interval_hours: int = 24
    storage_gc_grace_hours: int = 24

    # Search: a vector list and a full-text list are merged by reciprocal rank fusion
    # (score = sum of 1 / (rrf_k + rank)); higher: the order of each list matters less
    rrf_k: int = 60

    # Chunking (tokens are approximated: ~4 characters per token)
    chunk_size_tokens: int = 600
    chunk_overlap_tokens: int = 80

    # Estimate suggestions (docs/rag/estimate-suggestion-plan.md)
    # Similar tasks read from the index per draft
    estimate_candidates: int = 20
    # References below this similarity are ignored
    estimate_min_similarity: float = 0.65
    # Fewer valid references than this: no suggestion
    estimate_min_references: int = 3
    estimate_max_references: int = 8
    # Weight multiplier of the references of the same project
    estimate_same_project_boost: float = 1.25

    # Assignee suggestions: similar tasks read from the index per draft
    assignee_candidates: int = 20
    # Similar tasks below this similarity are ignored
    assignee_min_similarity: float = 0.65
    # People suggested at most
    assignee_max_suggestions: int = 3

    # Related content of a saved work item (tab "Relacionados")
    related_tasks_limit: int = 5
    related_documents_limit: int = 3
    related_min_similarity: float = 0.65

    # Estimate review: finished tasks checked per project listing (the most recent ones)
    estimate_review_limit: int = 50

    # LLM (Gemini API, same key as the embeddings)
    llm_timeout_seconds: int = 180
    assistant_llm_model: str = "gemini-3.8-flash"
    assistant_history_messages: int = 10
    assistant_max_references: int = 6
    assistant_min_similarity: float = 0.6

    # Bug resolution proposals (docs/rag/bug-resolution-plan.md)
    bug_suggestion_llm_model: str = "gemini-3.8-flash"
    bug_candidates: int = 20
    bug_min_similarity: float = 0.65
    bug_max_references: int = 6
    bug_same_project_boost: float = 1.25
    # Weight multiplier of the references whose resolution is documented
    bug_documented_boost: float = 1.2
    bug_context_max_comments: int = 5
    # A new request for the same bug, unchanged, returns the last proposals
    bug_suggestion_cache_hours: int = 24
    bug_suggestion_max_per_hour: int = 20

    # Project planning (docs/rag/project-planning-plan.md)
    planning_llm_model: str = "gemini-3.8-flash"
    plan_max_epics: int = 10
    plan_max_tasks: int = 60
    plan_max_reference_projects: int = 4
    plan_min_project_similarity: float = 0.6
    # Score of a project: weight of its own chunk and of its most similar tasks
    plan_project_weight: float = 0.4
    plan_tasks_weight: float = 0.6
    # Budget of the reference projects in the prompt (tokens, ~4 characters each)
    plan_max_context_tokens: int = 12000
    plan_max_drafts_per_hour: int = 10
    # Drafts not applied are deleted after this
    plan_draft_retention_days: int = 30

    # Synchronization of the index with core (polling)
    sync_interval_seconds: int = 60
    # Every pass re-reads the last minutes to catch transactions committed late
    sync_overlap_minutes: int = 5
    # Rows of core read per query while polling
    sync_batch_size: int = 500

    # Worker (python -m app.worker)
    # Seconds to wait when there is nothing to do
    worker_idle_seconds: float = 2.0
    # Sync jobs processed together (their texts are embedded in one request)
    worker_sync_batch_size: int = 50
    # A job taken by a worker that has not finished after this is taken again
    job_lease_seconds: int = 900
    # Wait before retrying a failed job: base * 2^(attempt - 1)
    job_retry_base_seconds: int = 30

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def embedding_model_id(self) -> str:
        """Identifier stored in ``chunk_embeddings.embedding_model``: everything that
        changes the vector, so vectors of different models are never compared."""
        return f"{self.embedding_model}@{self.embedding_dimensions}"


settings = Settings()
