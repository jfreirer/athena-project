import pytest

from app.core.config import settings
from app.main import check_embedding_dimensions


def test_embedding_dimensions_must_match_the_vector_column(monkeypatch):
    check_embedding_dimensions()
    monkeypatch.setattr(settings, "embedding_dimensions", 1536)
    with pytest.raises(RuntimeError, match="768"):
        check_embedding_dimensions()


def test_embedding_model_id_includes_the_dimension():
    assert settings.embedding_model_id == "gemini-embedding-001@768"


def test_assistant_model_default():
    assert settings.assistant_llm_model == "gemini-3.8-flash"


def test_assistant_search_defaults():
    assert settings.assistant_history_messages == 10
    assert settings.assistant_max_references == 6
    assert settings.assistant_min_similarity == 0.6
