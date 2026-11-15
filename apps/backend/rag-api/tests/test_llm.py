from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.core.llm import ChatMessage, GeminiLLM, LLMError


class FakeModels:
    def __init__(self, *, response=None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict] = []

    async def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


class FakeClient:
    def __init__(self, models: FakeModels) -> None:
        self.aio = SimpleNamespace(models=models)


def response(*, text: str, model: str = "gemini-chat", prompt_tokens: int = 12, out_tokens: int = 7):
    usage = SimpleNamespace(
        prompt_token_count=prompt_tokens,
        candidates_token_count=out_tokens,
    )
    return SimpleNamespace(text=text, model_version=model, usage_metadata=usage)


@pytest.mark.asyncio
async def test_chat_maps_roles_and_common_config(monkeypatch):
    monkeypatch.setattr(settings, "google_api_key", SecretStr("test-key"))
    llm = GeminiLLM()
    models = FakeModels(response=response(text="  respuesta final  ", model="gemini-3.8-flash"))
    llm.client = FakeClient(models)

    generation = await llm.chat(
        model="assistant-model",
        system="Asistente útil",
        messages=[
            ChatMessage(role="user", content="Hola"),
            ChatMessage(role="assistant", content="Te escucho"),
            ChatMessage(role="user", content=""),
        ],
    )

    assert generation.text == "respuesta final"
    assert generation.model == "gemini-3.8-flash"
    assert generation.input_tokens == 12
    assert generation.output_tokens == 7

    [call] = models.calls
    assert call["model"] == "assistant-model"
    assert [content.role for content in call["contents"]] == ["user", "model"]
    assert [content.parts[0].text for content in call["contents"]] == ["Hola", "Te escucho"]

    config = call["config"]
    assert config.system_instruction == "Asistente útil"
    assert config.temperature == 0.2
    assert config.automatic_function_calling.disable is True
    assert config.thinking_config.thinking_level.value == "LOW"


@pytest.mark.asyncio
async def test_chat_wraps_provider_errors(monkeypatch):
    monkeypatch.setattr(settings, "google_api_key", SecretStr("test-key"))
    llm = GeminiLLM()
    llm.client = FakeClient(FakeModels(error=RuntimeError("boom")))

    with pytest.raises(LLMError, match="RuntimeError: boom"):
        await llm.chat(
            model="assistant-model",
            system="Asistente útil",
            messages=[ChatMessage(role="user", content="Hola")],
        )


@pytest.mark.asyncio
async def test_chat_rejects_empty_response(monkeypatch):
    monkeypatch.setattr(settings, "google_api_key", SecretStr("test-key"))
    llm = GeminiLLM()
    llm.client = FakeClient(FakeModels(response=response(text="   ")))

    with pytest.raises(LLMError, match="empty response from model"):
        await llm.chat(
            model="assistant-model",
            system="Asistente útil",
            messages=[ChatMessage(role="user", content="Hola")],
        )
