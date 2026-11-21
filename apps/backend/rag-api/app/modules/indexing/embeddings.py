"""Chunking of texts (documents and core entities) and the embedding models.

Tokens are approximated (~4 characters per token): exact counts would need the
tokenizer of the model, and the chunk size only has to stay well below the
model's limit (2048 tokens for gemini-embedding-001). Every chunk that repeats a
header (what the text is about) counts the header in its size, so header and body
together never go over the chunk size, which in turn never goes over the model's limit.
"""

import asyncio
import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any, Protocol

from fastapi import Depends
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core import runtime_settings
from app.core.config import settings

from .extraction import Section

CHARS_PER_TOKEN = 4
# Room left for the text of a chunk, however long its header is
MIN_BODY_TOKENS = 100


def approx_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / CHARS_PER_TOKEN))


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class ChunkText:
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def token_count(self) -> int:
        return approx_tokens(self.content)

    @property
    def content_hash(self) -> str:
        return sha256(self.content)


def max_chunk_tokens() -> int:
    """Size of a chunk, header included: the configured one, never above the model's limit."""
    return max(1, min(settings.chunk_size_tokens, settings.embedding_max_input_tokens))


def splitter(size: int | None = None) -> RecursiveCharacterTextSplitter:
    size = size or max_chunk_tokens()
    return RecursiveCharacterTextSplitter(
        chunk_size=size,
        # Always smaller than the chunk (a short body budget shrinks it too)
        chunk_overlap=min(settings.chunk_overlap_tokens, size // 4),
        length_function=approx_tokens,
        # Paragraphs, lines, sentences, words
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def chunk_with_header(header: str, body: str, metadata: dict[str, Any]) -> list[ChunkText]:
    """Splits ``body`` and repeats ``header`` (what the text is about) in every chunk. The
    header counts in the size of the chunks."""
    body = body.strip()
    if not body:
        return [ChunkText(header, metadata)]
    size = max_chunk_tokens()
    budget = max(size - approx_tokens(header) - 1, min(MIN_BODY_TOKENS, size // 2))
    return [
        ChunkText(f"{header}\n\n{piece.strip()}", dict(metadata))
        for piece in splitter(budget).split_text(body)
        if piece.strip()
    ]


# Where in the document a section is, in Spanish like the rest of the indexed text
def _location(metadata: dict[str, Any]) -> str:
    if "page" in metadata:
        return f"página {metadata['page']}"
    if "slide" in metadata:
        return f"diapositiva {metadata['slide']}"
    if "sheet" in metadata:
        return f"hoja «{metadata['sheet']}»"
    if "heading" in metadata:
        return f"sección «{metadata['heading']}»"
    return ""


def document_header(title: str, metadata: dict[str, Any] | None = None) -> str:
    """What every chunk of a document says first: the document and where in it the text is."""
    location = _location(metadata or {})
    return f"Documento «{title}» · {location}" if location else f"Documento «{title}»"


def chunk_sections(sections: Sequence[Section], *, title: str | None = None) -> list[ChunkText]:
    """Chunks of each section (never crossing sections), with its metadata. With a
    ``title``, each one starts with the document and the place of the section in it, so a
    chunk says what it belongs to even when its text does not."""
    if title is None:
        text_splitter = splitter()
        return [
            ChunkText(piece.strip(), dict(section.metadata))
            for section in sections
            for piece in text_splitter.split_text(section.text)
            if piece.strip()
        ]
    return [
        chunk
        for section in sections
        for chunk in chunk_with_header(
            document_header(title, section.metadata), section.text, section.metadata
        )
    ]


def description_chunks(title: str, description: str | None) -> list[ChunkText]:
    """What the user wrote about a document: the first chunks, apart from its text, so a
    search by what the document is about finds it even when its title or text do not."""
    if not description or not description.strip():
        return []
    return chunk_with_header(
        f"Documento «{title}» · descripción", description, {"part": "description"}
    )


def processing_config(*, parser: str | None = None) -> dict[str, Any]:
    """How a source was processed (recorded with each document version)."""
    config: dict[str, Any] = {
        "chunk_size_tokens": settings.chunk_size_tokens,
        "chunk_overlap_tokens": settings.chunk_overlap_tokens,
        "embedding_model": settings.embedding_model_id,
        "task_type": "RETRIEVAL_DOCUMENT",
    }
    if parser:
        config["parser"] = parser
    return config


# EMBEDDINGS


class EmbeddingError(Exception):
    """The embeddings provider failed (quota, network, 5xx). Retryable."""


class Embedder(Protocol):
    # Value stored in chunk_embeddings.embedding_model
    model_id: str

    async def embed_documents(
        self, texts: Sequence[str], titles: Sequence[str | None]
    ) -> list[list[float]]:
        """Vectors of texts to index (L2-normalized)."""
        ...

    async def embed_query(self, text: str) -> list[float]:
        """Vector of a search query (L2-normalized)."""
        ...

    async def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        """Vectors of several search queries in one request (L2-normalized)."""
        ...


def normalize(vector: Sequence[float]) -> list[float]:
    """L2 normalization: truncated Gemini vectors (MRL) are not normalized."""
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else list(vector)


class GeminiEmbedder:
    """gemini-embedding-001 through the Gemini API, truncated to the configured
    dimension. Documents use RETRIEVAL_DOCUMENT (with their title) and queries
    RETRIEVAL_QUERY: mixing task types makes results worse."""

    def __init__(self) -> None:
        self.model_id = settings.embedding_model_id
        self.dimensions = settings.embedding_dimensions
        # Built when first used, and again when the key changes (it is edited at runtime)
        self._key: str | None = None
        self._client = None

    @property
    def client(self):
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        key = runtime_settings.google_api_key()
        if key is None:
            raise EmbeddingError("The Google API key is not configured")
        if self._client is None or key != self._key:
            self._client = GoogleGenerativeAIEmbeddings(
                model=settings.embedding_model,
                google_api_key=key,
                output_dimensionality=self.dimensions,
            )
            self._key = key
        return self._client

    @client.setter
    def client(self, value) -> None:
        self._client = value
        self._key = runtime_settings.google_api_key()

    async def embed_documents(
        self, texts: Sequence[str], titles: Sequence[str | None]
    ) -> list[list[float]]:
        if not texts:
            return []
        try:
            vectors = await asyncio.to_thread(
                self.client.embed_documents,
                list(texts),
                batch_size=settings.embedding_batch_size,
                task_type="RETRIEVAL_DOCUMENT",
                titles=[title or "" for title in titles],
                output_dimensionality=self.dimensions,
            )
        except Exception as exc:
            raise EmbeddingError(f"{type(exc).__name__}: {exc}") from exc
        return [normalize(vector) for vector in vectors]

    async def embed_query(self, text: str) -> list[float]:
        try:
            vector = await asyncio.to_thread(
                self.client.embed_query,
                text,
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=self.dimensions,
            )
        except Exception as exc:
            raise EmbeddingError(f"{type(exc).__name__}: {exc}") from exc
        return normalize(vector)

    async def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            vectors = await asyncio.to_thread(
                self.client.embed_documents,
                list(texts),
                batch_size=settings.embedding_batch_size,
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=self.dimensions,
            )
        except Exception as exc:
            raise EmbeddingError(f"{type(exc).__name__}: {exc}") from exc
        return [normalize(vector) for vector in vectors]


_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = GeminiEmbedder()
    return _embedder


async def _embedder_dependency() -> Embedder:
    # Picks up a key changed from the Configuración screen
    await runtime_settings.refresh()
    return get_embedder()


# FastAPI dependency (tests override ``get_embedder`` through it)
EmbedderDependency = Annotated[Embedder, Depends(_embedder_dependency)]
