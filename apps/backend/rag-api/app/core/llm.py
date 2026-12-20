"""Language model (Gemini API).

The application uses ``LLM.generate`` for structured output and ``LLM.chat`` for
multi-turn conversational responses. Tests replace the provider with a fake.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated, Literal, Protocol

from fastapi import Depends
from pydantic import BaseModel, ValidationError

from app.core import runtime_settings
from app.core.config import settings


class LLMError(Exception):
    """The provider failed (quota, network, timeout, 5xx). Retryable."""


class LLMInvalidOutput(Exception):
    """The answer does not match the schema."""


@dataclass(frozen=True, slots=True)
class Generation[T: BaseModel]:
    output: T
    model: str
    input_tokens: int | None
    output_tokens: int | None


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True, slots=True)
class ChatGeneration:
    text: str
    model: str
    input_tokens: int | None
    output_tokens: int | None


class LLM(Protocol):
    async def generate[T: BaseModel](
        self, *, model: str, system: str, prompt: str, schema: type[T]
    ) -> Generation[T]: ...

    async def chat(
        self, *, model: str, system: str, messages: Sequence[ChatMessage]
    ) -> ChatGeneration: ...


class GeminiLLM:
    def __init__(self) -> None:
        from google.genai import types

        self.types = types
        # Built when first used, and again when the key changes (it is edited at runtime)
        self._key: str | None = None
        self._client = None
        if runtime_settings.google_api_key() is not None:
            self._build_client()

    def _build_client(self):
        from google import genai

        key = runtime_settings.google_api_key()
        if key is None:
            raise LLMError("The Google API key is not configured")
        self._client = genai.Client(
            api_key=key,
            http_options=self.types.HttpOptions(timeout=settings.llm_timeout_seconds * 1000),
        )
        self._key = key
        return self._client

    @property
    def client(self):
        if self._client is None or runtime_settings.google_api_key() != self._key:
            return self._build_client()
        return self._client

    @client.setter
    def client(self, value) -> None:
        # Tests replace it; it stays until the key changes
        self._client = value
        self._key = runtime_settings.google_api_key()

    def _base_config_kwargs(self, *, system: str) -> dict:
        types = self.types
        return {
            "system_instruction": system,
            "temperature": 0.2,
            "thinking_config": types.ThinkingConfig(thinking_level="low"),
            "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
        }

    @staticmethod
    def _usage(response) -> tuple[int | None, int | None]:
        usage = response.usage_metadata
        return (
            usage.prompt_token_count if usage else None,
            usage.candidates_token_count if usage else None,
        )

    @staticmethod
    def _gemini_role(role: str) -> str:
        return "model" if role == "assistant" else "user"

    async def generate[T: BaseModel](
        self, *, model: str, system: str, prompt: str, schema: type[T]
    ) -> Generation[T]:
        types = self.types
        try:
            response = await self.client.aio.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    **self._base_config_kwargs(system=system),
                ),
            )
        except Exception as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc
        try:
            output = schema.model_validate_json(response.text or "")
        except ValidationError as exc:
            raise LLMInvalidOutput(str(exc)) from exc
        input_tokens, output_tokens = self._usage(response)
        return Generation(
            output=output,
            model=response.model_version or model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

    async def chat(
        self, *, model: str, system: str, messages: Sequence[ChatMessage]
    ) -> ChatGeneration:
        types = self.types
        contents = [
            types.Content(
                role=self._gemini_role(message.role),
                parts=[types.Part.from_text(text=message.content)],
            )
            for message in messages
            if message.content
        ]
        try:
            response = await self.client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(**self._base_config_kwargs(system=system)),
            )
        except Exception as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc
        text = (response.text or "").strip()
        if not text:
            raise LLMError("empty response from model")
        input_tokens, output_tokens = self._usage(response)
        return ChatGeneration(
            text=text,
            model=response.model_version or model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )


_llm: LLM | None = None


def get_llm() -> LLM:
    global _llm
    if _llm is None:
        _llm = GeminiLLM()
    return _llm


async def _llm_dependency() -> LLM:
    # Picks up a key changed from the Configuración screen
    await runtime_settings.refresh()
    return get_llm()


LLMDependency = Annotated[LLM, Depends(_llm_dependency)]
