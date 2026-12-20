import re
import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.llm import ChatMessage, LLM, LLMError
from app.modules.auth.access import ContentAccess
from app.modules.auth.dependencies import TenantContext
from app.modules.indexing.embeddings import Embedder, EmbeddingError
from app.modules.search.service import Hit, SearchFilters, hybrid_search

from .schemas import MAX_MESSAGE_LENGTH, HistoryMessage, QueryResponse, SourceRead

SYSTEM_PROMPT = (
    "Eres el asistente de Athena. Responde en espanol de forma clara y accionable. "
    "Si usas el contexto recuperado, cita las fuentes con [n]. "
    "Si no hay informacion suficiente en el contexto, dilo explicitamente y evita inventar."
)

REWRITE_PROMPT = (
    "Reescribe la ultima pregunta del usuario para que se entienda sin la conversacion, "
    "usando solo lo que aparece en ella. No anadas datos nuevos. Responde unicamente con la "
    "pregunta reescrita, sin explicaciones. Si ya se entiende sola, devuelvela igual."
)

CODE_PATTERN = re.compile(r"\b[A-Za-z]{2,10}-\d+\b")


class ProjectNotFound(Exception):
    pass


class AssistantUnavailable(Exception):
    pass


def source_payload(index: int, hit: Hit) -> dict:
    return {
        "source_type": hit.source_type.value,
        "similarity": round(hit.similarity, 4),
        "content": hit.content,
        "metadata": hit.metadata,
        "project_id": str(hit.project_id) if hit.project_id else None,
        "task_id": str(hit.task_id) if hit.task_id else None,
        "task_key": hit.metadata.get("key") if hit.task_id else None,
        "comment_id": str(hit.comment_id) if hit.comment_id else None,
        "document_id": str(hit.document_id) if hit.document_id else None,
        "index": index,
    }


def context_prompt(query: str, sources: Sequence[dict]) -> str:
    if not sources:
        context = "No se recuperaron fragmentos relevantes del indice."
    else:
        parts = []
        for source in sources:
            key = source.get("task_key")
            label = key or source["source_type"]
            parts.append(
                f"[{source['index']}] ({label}, similitud {source['similarity']})\n{source['content']}"
            )
        context = "\n\n".join(parts)
    return (
        f"Pregunta del usuario:\n{query}\n\n"
        f"Contexto recuperado:\n{context}\n\n"
        "Instrucciones:\n"
        "- Prioriza el contexto recuperado.\n"
        "- Cita con [n] cuando uses una fuente del contexto.\n"
        "- Si falta informacion, dilo explicitamente."
    )


async def standalone_query(query: str, history: Sequence[HistoryMessage], llm: LLM) -> str:
    """The question as it reads without the conversation, to search with it. Without history,
    or if the rewrite fails, the question is used as it is."""
    if not history:
        return query
    recent = list(history)[-max(0, settings.assistant_history_messages) :]
    messages = [ChatMessage(role=message.role, content=message.content) for message in recent]
    messages.append(ChatMessage(role="user", content=f"Pregunta: {query}"))
    try:
        generation = await llm.chat(
            model=settings.assistant_llm_model,
            system=REWRITE_PROMPT,
            messages=messages,
        )
    except LLMError:
        return query
    rewritten = generation.text.strip()
    if not rewritten or len(rewritten) > MAX_MESSAGE_LENGTH:
        return query
    # A code of the question (ATH-12) must reach the search even if the rewrite drops it
    missing = [code for code in CODE_PATTERN.findall(query) if code not in rewritten]
    return " ".join([rewritten, *missing])


class AssistantService:
    """Answers questions over the indexed content. It stores nothing: the caller keeps the
    conversation and sends the previous turns as ``history``."""

    def __init__(self, db: AsyncSession, tenant: TenantContext):
        self.db = db
        self.tenant = tenant
        self.access = ContentAccess(db, tenant)

    async def query(
        self,
        *,
        query: str,
        project_id: uuid.UUID | None,
        history: Sequence[HistoryMessage],
        visible_project_ids: list[uuid.UUID],
        embedder: Embedder,
        llm: LLM,
    ) -> QueryResponse:
        if project_id is not None and not await self.access.can_read(project_id):
            raise ProjectNotFound()
        visible = [project_id] if project_id is not None else visible_project_ids

        search_query = await standalone_query(query, history, llm)
        try:
            vector = await embedder.embed_query(search_query)
        except EmbeddingError as exc:
            raise AssistantUnavailable() from exc

        hits = await hybrid_search(
            self.db,
            vector,
            search_query,
            SearchFilters(
                organization_id=self.tenant.organization_id,
                visible_project_ids=visible,
            ),
            embedding_model=embedder.model_id,
            limit=max(settings.assistant_max_references * 3, settings.assistant_max_references),
        )
        # A chunk with a code of the question (ATH-12) is kept: it is what was asked about
        hits = [
            hit for hit in hits if hit.similarity >= settings.assistant_min_similarity or hit.exact
        ][: settings.assistant_max_references]
        sources = [source_payload(index, hit) for index, hit in enumerate(hits, start=1)]

        recent = list(history)[-max(0, settings.assistant_history_messages) :]
        messages = [ChatMessage(role=message.role, content=message.content) for message in recent]
        messages.append(ChatMessage(role="user", content=context_prompt(query, sources)))
        try:
            generation = await llm.chat(
                model=settings.assistant_llm_model,
                system=SYSTEM_PROMPT,
                messages=messages,
            )
        except LLMError as exc:
            raise AssistantUnavailable() from exc

        return QueryResponse(
            content=generation.text,
            sources=[SourceRead(**source) for source in sources],
            model=generation.model,
            input_tokens=generation.input_tokens,
            output_tokens=generation.output_tokens,
        )
