"""Builders of test files and a fake embedding model (tests never call Gemini)."""

import hashlib
import io
from collections.abc import Sequence

from app.core.config import settings
from app.modules.indexing.embeddings import EmbeddingError, normalize
from app.modules.indexing.models import EMBEDDING_DIMENSIONS


class FakeEmbedder:
    """Deterministic vectors from the hash of the text. Records every call and can be
    told to fail like the real provider (quota, network)."""

    def __init__(self) -> None:
        self.model_id = settings.embedding_model_id
        self.calls: list[list[str]] = []
        self.titles: list[list[str | None]] = []
        self.queries: list[str] = []
        # Vector returned for every query (tests that control similarities)
        self.query_vector: list[float] | None = None
        self.fail = False

    @staticmethod
    def vector(text: str) -> list[float]:
        digest = hashlib.sha256(text.encode()).digest()
        values = [digest[index % len(digest)] - 127.5 for index in range(EMBEDDING_DIMENSIONS)]
        return normalize(values)

    async def embed_documents(
        self, texts: Sequence[str], titles: Sequence[str | None]
    ) -> list[list[float]]:
        if self.fail:
            raise EmbeddingError("429 RESOURCE_EXHAUSTED")
        self.calls.append(list(texts))
        self.titles.append(list(titles))
        return [self.vector(text) for text in texts]

    async def embed_query(self, text: str) -> list[float]:
        if self.fail:
            raise EmbeddingError("429 RESOURCE_EXHAUSTED")
        self.queries.append(text)
        return self.query_vector or self.vector(text)

    async def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        if self.fail:
            raise EmbeddingError("429 RESOURCE_EXHAUSTED")
        self.queries.extend(texts)
        return [self.query_vector or self.vector(text) for text in texts]

    @property
    def embedded_texts(self) -> list[str]:
        return [text for call in self.calls for text in call]


def pdf_with_pages(*pages: str) -> bytes:
    """A minimal valid PDF with one line of ASCII text per page."""
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"",  # pages, below
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    kids = []
    for text in pages:
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
        page_number, content_number = len(objects) + 1, len(objects) + 2
        kids.append(f"{page_number} 0 R")
        objects.append(
            (
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_number} 0 R >>"
            ).encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>".encode()

    output = io.BytesIO()
    output.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(output.tell())
        output.write(b"%d 0 obj\n" % number + body + b"\nendobj\n")
    xref = output.tell()
    output.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for offset in offsets:
        output.write(b"%010d 00000 n \n" % offset)
    output.write(
        b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    )
    return output.getvalue()


def docx_document() -> bytes:
    import docx

    document = docx.Document()
    document.add_heading("Vacaciones", level=1)
    document.add_paragraph("Cada persona tiene 23 días laborables al año.")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Antigüedad", "Días extra"
    table.cell(1, 0).text, table.cell(1, 1).text = "5 años", "2"
    document.add_heading("Gastos", level=1)
    document.add_paragraph("Las dietas se justifican con factura.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def xlsx_workbook() -> bytes:
    import openpyxl

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Tarifas"
    sheet.append(["Perfil", "Precio/hora"])
    sheet.append(["Senior", 60])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def pptx_presentation() -> bytes:
    from pptx import Presentation

    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Roadmap 2027"
    slide.placeholders[1].text = "Lanzar la búsqueda semántica"
    slide.notes_slide.notes_text_frame.text = "Hablar de costes"
    buffer = io.BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


def vector_with_similarity(similarity: float, axis: int) -> list[float]:
    """A unit vector whose cosine similarity with ``axis_vector(0)`` is ``similarity``
    (``axis`` > 0 makes different vectors with the same similarity)."""
    import math

    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[0] = similarity
    vector[axis] = math.sqrt(max(0.0, 1 - similarity**2))
    return vector


def axis_vector(axis: int = 0) -> list[float]:
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[axis] = 1.0
    return vector


class FakeEffort:
    """domain-api's /internal/tasks/effort: returns the given items, filtered by the
    organization-independent arguments like domain-api does (projects and tasks)."""

    def __init__(self, items: list[dict] | None = None) -> None:
        self.items = items or []
        self.calls: list[dict] = []
        self.fail = False

    async def task_effort(self, organization_id, project_ids, task_ids) -> list[dict]:
        from app.core.domain_api_client import DomainApiUnavailable

        if self.fail:
            raise DomainApiUnavailable("down")
        self.calls.append(
            {
                "organization_id": organization_id,
                "project_ids": list(project_ids),
                "task_ids": list(task_ids),
            }
        )
        return [
            item
            for item in self.items
            if item["task_id"] in set(task_ids) and item["project_id"] in set(project_ids)
        ]


class FakeLLM:
    """Returns the queued outputs (or raises the queued exceptions), in order."""

    def __init__(self, *outputs, chat_outputs=()) -> None:
        self.outputs = list(outputs)
        self.chat_outputs = list(chat_outputs)
        self.calls: list[dict] = []
        self.chat_calls: list[dict] = []

    async def generate(self, *, model, system, prompt, schema):
        from app.core.llm import Generation

        self.calls.append({"model": model, "system": system, "prompt": prompt})
        output = self.outputs.pop(0)
        if isinstance(output, Exception):
            raise output
        return Generation(
            output=schema.model_validate(output), model=model, input_tokens=100, output_tokens=50
        )

    async def chat(self, *, model, system, messages):
        from app.core.llm import ChatGeneration

        self.chat_calls.append(
            {
                "model": model,
                "system": system,
                "messages": list(messages),
            }
        )
        if not self.chat_outputs:
            raise AssertionError("No chat output queued")
        output = self.chat_outputs.pop(0)
        if isinstance(output, Exception):
            raise output
        return ChatGeneration(text=output, model=model, input_tokens=100, output_tokens=50)


class FakeBugs:
    """domain-api's bug endpoints: a snapshot per number and the resolved bugs."""

    def __init__(self) -> None:
        self.snapshots: dict[int, dict] = {}
        self.resolved: list[dict] = []
        self.context_calls: list[dict] = []
        self.fail = False

    async def snapshot(self, organization_id, project_id, number) -> dict:
        from app.core.domain_api_client import DomainApiError, DomainApiUnavailable

        if self.fail:
            raise DomainApiUnavailable("down")
        if number not in self.snapshots:
            raise DomainApiError(404, "Task not found")
        return self.snapshots[number]

    async def resolution_context(self, organization_id, project_ids, task_ids) -> list[dict]:
        self.context_calls.append({"project_ids": list(project_ids), "task_ids": list(task_ids)})
        wanted = {str(task_id) for task_id in task_ids}
        allowed = {str(project_id) for project_id in project_ids}
        return [
            item
            for item in self.resolved
            if item["task_id"] in wanted and item["project_id"] in allowed
        ]


class FakeStructure:
    """domain-api's /internal/projects/structure: the given projects, filtered by id."""

    def __init__(self, projects: list[dict] | None = None) -> None:
        self.projects = projects or []
        self.calls: list[list] = []

    async def project_structure(self, organization_id, project_ids) -> list[dict]:
        self.calls.append(list(project_ids))
        wanted = {str(project_id) for project_id in project_ids}
        return [project for project in self.projects if project["project_id"] in wanted]
