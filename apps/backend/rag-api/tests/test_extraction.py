"""Text extraction and chunking."""

import pytest

from app.core.config import settings
from app.modules.indexing.embeddings import approx_tokens, chunk_sections, normalize
from app.modules.indexing.extraction import (
    DOCX,
    PDF,
    PPTX,
    XLSX,
    ExtractionError,
    Section,
    extract_sections,
)
from tests.fakes import docx_document, pdf_with_pages, pptx_presentation, xlsx_workbook


def test_pdf_pages():
    sections = extract_sections(pdf_with_pages("Vacation policy", "", "Expenses (2026)"), PDF)
    # The empty page is dropped
    assert [(section.text, section.metadata) for section in sections] == [
        ("Vacation policy", {"page": 1}),
        ("Expenses (2026)", {"page": 3}),
    ]


def test_damaged_pdf():
    with pytest.raises(ExtractionError):
        extract_sections(b"%PDF-1.7\nnot really a pdf", PDF)


def test_docx_sections_by_heading_with_tables():
    sections = extract_sections(docx_document(), DOCX)
    assert [section.metadata for section in sections] == [
        {"heading": "Vacaciones"},
        {"heading": "Gastos"},
    ]
    assert "23 días laborables" in sections[0].text
    assert "Antigüedad | Días extra" in sections[0].text
    assert sections[1].text == "Gastos\nLas dietas se justifican con factura."


def test_xlsx_sheets():
    [section] = extract_sections(xlsx_workbook(), XLSX)
    assert section.metadata == {"sheet": "Tarifas"}
    assert section.text == "Perfil | Precio/hora\nSenior | 60"


def test_pptx_slides_with_notes():
    [section] = extract_sections(pptx_presentation(), PPTX)
    assert section.metadata == {"slide": 1}
    assert section.text == "Roadmap 2027\nLanzar la búsqueda semántica\nNotas: Hablar de costes"


def test_text_without_nul_characters():
    [section] = extract_sections("\ufeff# Título\x00\n\ntexto  \n".encode(), "text/markdown")
    assert section.text == "# Título\n\ntexto"


def test_csv_rows():
    [section] = extract_sections(b"a;b\n1;2\n", "text/csv")
    assert section.text == "a | b\n1 | 2"


def test_chunks_stay_within_size_and_overlap(monkeypatch):
    monkeypatch.setattr(settings, "chunk_size_tokens", 50)
    monkeypatch.setattr(settings, "chunk_overlap_tokens", 10)
    sentences = " ".join(f"Frase número {number} del documento." for number in range(60))
    chunks = chunk_sections([Section(sentences, {"page": 2}), Section("Corto", {"page": 3})])

    assert len(chunks) > 5
    assert all(approx_tokens(chunk.content) <= 50 for chunk in chunks)
    assert chunks[-1].content == "Corto" and chunks[-1].metadata == {"page": 3}
    assert all(chunk.metadata == {"page": 2} for chunk in chunks[:-1])
    # Consecutive chunks overlap
    assert chunks[0].content.split()[-1] in chunks[1].content


def test_chunks_start_with_the_document_and_the_place_in_it():
    sections = [
        Section("uno", {"page": 2}),
        Section("dos", {"slide": 4}),
        Section("tres", {"sheet": "Ventas"}),
        Section("cuatro", {"heading": "Alcance"}),
        Section("cinco"),
    ]
    assert [chunk.content for chunk in chunk_sections(sections, title="Plan")] == [
        "Documento «Plan» · página 2\n\nuno",
        "Documento «Plan» · diapositiva 4\n\ndos",
        "Documento «Plan» · hoja «Ventas»\n\ntres",
        "Documento «Plan» · sección «Alcance»\n\ncuatro",
        "Documento «Plan»\n\ncinco",
    ]


def test_the_header_counts_in_the_size_of_the_chunks(monkeypatch):
    monkeypatch.setattr(settings, "chunk_size_tokens", 60)
    monkeypatch.setattr(settings, "chunk_overlap_tokens", 10)
    text = " ".join(f"Frase número {number} del documento." for number in range(60))
    chunks = chunk_sections([Section(text, {"page": 1})], title="Un documento con título")
    assert len(chunks) > 5
    assert all(approx_tokens(chunk.content) <= 60 for chunk in chunks)
    header = "Documento «Un documento con título» · página 1"
    assert all(chunk.content.startswith(header) for chunk in chunks)

def test_chunks_never_go_over_the_limit_of_the_model(monkeypatch):
    monkeypatch.setattr(settings, "chunk_size_tokens", 5000)
    monkeypatch.setattr(settings, "embedding_max_input_tokens", 200)
    text = " ".join(f"Frase número {number} del documento." for number in range(400))
    chunks = chunk_sections([Section(text)])
    assert all(approx_tokens(chunk.content) <= 200 for chunk in chunks)


def test_normalize():
    assert normalize([3.0, 4.0]) == [0.6, 0.8]
    assert normalize([0.0, 0.0]) == [0.0, 0.0]
