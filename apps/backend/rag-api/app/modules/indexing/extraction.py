"""Text extraction of the uploaded files, by type (the type detected on upload).

Each extractor returns sections: a piece of text with where it comes from (page,
slide, sheet, heading). Chunks never cross sections, so a search result can say
where in the document it is.
"""

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


@dataclass(frozen=True, slots=True)
class Section:
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class ExtractionError(Exception):
    """The file cannot be read (damaged, encrypted, unsupported). Not retryable."""


def _clean(text: str) -> str:
    # Drop NUL characters (Postgres rejects them) and trailing spaces of lines
    lines = (line.rstrip() for line in text.replace("\x00", "").splitlines())
    return "\n".join(lines).strip()


def _pdf(content: bytes) -> list[Section]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            # Empty password: many PDFs are "encrypted" only against editing
            if not reader.decrypt(""):
                raise ExtractionError("The PDF is password protected")
        return [
            Section(page.extract_text() or "", {"page": number})
            for number, page in enumerate(reader.pages, start=1)
        ]
    except PdfReadError as exc:
        raise ExtractionError(f"Unreadable PDF: {exc}") from exc


def _docx(content: bytes) -> list[Section]:
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    try:
        document = docx.Document(io.BytesIO(content))
    except Exception as exc:
        raise ExtractionError(f"Unreadable DOCX: {exc}") from exc

    sections: list[Section] = []
    heading: str | None = None
    lines: list[str] = []

    def close() -> None:
        if lines:
            sections.append(Section("\n".join(lines), {"heading": heading} if heading else {}))
            lines.clear()

    # Paragraphs and tables in document order
    for block in document.iter_inner_content():
        if isinstance(block, Paragraph):
            text = block.text.strip()
            style = (block.style.name if block.style is not None else "") or ""
            if style.startswith("Heading") or style == "Title":
                close()
                heading = text or heading
                if text:
                    lines.append(text)
            elif text:
                lines.append(text)
        elif isinstance(block, Table):
            for row in block.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    lines.append(" | ".join(cells))
    close()
    return sections


def _xlsx(content: bytes) -> list[Section]:
    import openpyxl

    try:
        workbook = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise ExtractionError(f"Unreadable XLSX: {exc}") from exc
    sections = []
    try:
        for sheet in workbook.worksheets:
            rows = []
            for row in sheet.iter_rows(values_only=True):
                cells = ["" if value is None else str(value) for value in row]
                if any(cells):
                    rows.append(" | ".join(cells).rstrip(" |"))
            sections.append(Section("\n".join(rows), {"sheet": sheet.title}))
    finally:
        workbook.close()
    return sections


def _pptx(content: bytes) -> list[Section]:
    from pptx import Presentation

    try:
        presentation = Presentation(io.BytesIO(content))
    except Exception as exc:
        raise ExtractionError(f"Unreadable PPTX: {exc}") from exc
    sections = []
    for number, slide in enumerate(presentation.slides, start=1):
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text_frame.text.strip():
                texts.append(shape.text_frame.text.strip())
            elif getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    if any(cells):
                        texts.append(" | ".join(cells))
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                texts.append(f"Notas: {notes}")
        sections.append(Section("\n".join(texts), {"slide": number}))
    return sections


def _text(content: bytes) -> list[Section]:
    return [Section(content.decode("utf-8-sig"))]


def _csv(content: bytes) -> list[Section]:
    text = content.decode("utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text[:4096])
        rows = csv.reader(io.StringIO(text), dialect)
        return [Section("\n".join(" | ".join(row) for row in rows if any(row)))]
    except csv.Error:
        return [Section(text)]


EXTRACTORS: dict[str, Callable[[bytes], list[Section]]] = {
    PDF: _pdf,
    DOCX: _docx,
    XLSX: _xlsx,
    PPTX: _pptx,
    "text/markdown": _text,
    "text/plain": _text,
    "text/csv": _csv,
}


def extract_sections(content: bytes, mime_type: str) -> list[Section]:
    """Sections with text (empty ones dropped). Blocking: run it in a thread."""
    extractor = EXTRACTORS.get(mime_type)
    if extractor is None:
        raise ExtractionError(f"No extractor for {mime_type}")
    sections = (Section(_clean(section.text), section.metadata) for section in extractor(content))
    return [section for section in sections if section.text]


def parser_version(mime_type: str) -> str:
    """Library (and version) used to read a type, recorded in processing_config."""
    from importlib.metadata import version

    package = {PDF: "pypdf", DOCX: "python-docx", XLSX: "openpyxl", PPTX: "python-pptx"}.get(
        mime_type
    )
    return f"{package} {version(package)}" if package else "text"
