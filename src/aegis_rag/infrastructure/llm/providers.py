"""
# src/aegis_rag/infrastructure/llm/providers.py

Concrete provider adapters. Each wraps one SDK behind ILLMProvider.
New providers: add a class + a `match` arm in `build_provider`.
"""
from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any

from aegis_rag.core.config import LLMProvider, Settings
from aegis_rag.core.exceptions import ConfigurationError
from aegis_rag.domain.interfaces.llm import (
    FinishReason,
    ILLMProvider,
    LLMRequest,
    StreamChunk,
    TokenUsage,
)
from aegis_rag.infrastructure.llm.base import Completion, LLMErrorMapper


# ─── OpenAI-compatible base (openai, openrouter, vercel, ollama) ──────────────

class BaseOpenAICompatible(ILLMProvider):
    """Shared plumbing for any OpenAI-compatible /chat/completions endpoint."""

    name: str = "openai-compatible"

    def __init__(
        self,
        api_key: str,
        base_url: str | None,
        model: str,
        temperature: float,
        max_tokens: int,
        timeout: float,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._client: Any = None  # lazy

    def _get_client(self):
        if self._client is None:
            try:
                from openai import AsyncOpenAI
            except ImportError as exc:
                raise ConfigurationError(
                    f"{self.name}: `pip install openai` required"
                ) from exc
            self._client = AsyncOpenAI(
                api_key=self._api_key or "missing",
                base_url=self._base_url,
                timeout=self._timeout,
            )
        return self._client

    async def complete(self, request: LLMRequest) -> Completion:
        client = self._get_client()
        started = time.perf_counter()

        messages = [{"role": m.role.value, "content": m.content} for m in request.messages]
        kwargs: dict[str, Any] = {
            "model": request.model or self._model,
            "messages": messages,
            "temperature": request.temperature if request.temperature is not None else self._temperature,
            "max_tokens": request.max_tokens if request.max_tokens is not None else self._max_tokens,
        }
        if request.top_p is not None:
            kwargs["top_p"] = request.top_p
        if request.stop:
            kwargs["stop"] = list(request.stop)
        if request.response_format:
            kwargs["response_format"] = request.response_format
        if request.tools:
            kwargs["tools"] = request.tools

        try:
            resp = await client.chat.completions.create(**kwargs)
        except Exception as exc:
            raise LLMErrorMapper.map(self.name, exc) from exc

        elapsed = (time.perf_counter() - started) * 1000
        choice = resp.choices[0]
        usage = TokenUsage(
            prompt_tokens=getattr(resp.usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(resp.usage, "completion_tokens", 0) or 0,
        )

        return Completion(
            text=choice.message.content or "",
            provider=self.name,
            model=resp.model or self._model,
            usage=usage,
            finish_reason=FinishReason(choice.finish_reason or "stop"),
            latency_ms=elapsed,
            raw=resp.model_dump() if hasattr(resp, "model_dump") else None,
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamChunk]:
        client = self._get_client()
        messages = [{"role": m.role.value, "content": m.content} for m in request.messages]

        kwargs: dict[str, Any] = {
            "model": request.model or self._model,
            "messages": messages,
            "temperature": request.temperature if request.temperature is not None else self._temperature,
            "max_tokens": request.max_tokens if request.max_tokens is not None else self._max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }

        try:
            async for chunk in await client.chat.completions.create(**kwargs):
                if chunk.choices:
                    delta = chunk.choices[0].delta.content or ""
                    fr = chunk.choices[0].finish_reason
                    yield StreamChunk(
                        delta=delta,
                        is_final=fr is not None,
                        finish_reason=FinishReason(fr) if fr else None,
                    )
                elif hasattr(chunk, "usage") and chunk.usage:
                    yield StreamChunk(
                        delta="",
                        is_final=True,
                        usage=TokenUsage(
                            prompt_tokens=chunk.usage.prompt_tokens or 0,
                            completion_tokens=chunk.usage.completion_tokens or 0,
                        ),
                    )
        except Exception as exc:
            raise LLMErrorMapper.map(self.name, exc) from exc

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    async def health_check(self) -> bool:
        try:
            client = self._get_client()
            await client.models.list()
            return True
        except Exception:
            return False


class OpenAIProvider(BaseOpenAICompatible):
    name = "openai"


class OpenRouterProvider(BaseOpenAICompatible):
    name = "openrouter"


class VercelAIProvider(BaseOpenAICompatible):
    name = "vercel"


class OllamaProvider(BaseOpenAICompatible):
    name = "ollama"

    def __init__(self, model: str, temperature: float, max_tokens: int,
                 timeout: float, base_url: str | None = None) -> None:
        super().__init__("", base_url or "http://localhost:11434/v1",
                         model, temperature, max_tokens, timeout)


# ─── Gemini ────────────────────────────────────────────────────────────────────

class GeminiProvider(ILLMProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, temperature: float,
                 max_tokens: int, timeout: float) -> None:
        self._api_key = api_key
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._client: Any = None

    def _get_client(self):
        if self._client is None:
            try:
                from google import genai
            except ImportError as exc:
                raise ConfigurationError(
                    f"{self.name}: `pip install google-genai` required"
                ) from exc
            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _build_config(self, request: LLMRequest):
        from google.genai import types
        return types.GenerateContentConfig(
            system_instruction=(
                request.messages[0].content
                if request.messages and request.messages[0].role.value == "system"
                else None
            ),
            temperature=request.temperature if request.temperature is not None else self._temperature,
            max_output_tokens=request.max_tokens if request.max_tokens is not None else self._max_tokens,
        )

    async def complete(self, request: LLMRequest) -> Completion:
        import asyncio as _asyncio
        client = self._get_client()
        started = time.perf_counter()

        # Skip the system message for the `contents` param
        contents = [m.content for m in request.messages if m.role.value != "system"] or [
            request.messages[-1].content
        ]

        try:
            resp = await _asyncio.wait_for(
                client.aio.models.generate_content(
                    model=request.model or self._model,
                    contents=contents,
                    config=self._build_config(request),
                ),
                timeout=self._timeout,
            )
        except Exception as exc:
            raise LLMErrorMapper.map(self.name, exc) from exc

        elapsed = (time.perf_counter() - started) * 1000
        usage_meta = getattr(resp, "usage_metadata", None)
        usage = TokenUsage(
            prompt_tokens=getattr(usage_meta, "prompt_token_count", 0) or 0,
            completion_tokens=getattr(usage_meta, "candidates_token_count", 0) or 0,
        )

        return Completion(
            text=resp.text or "",
            provider=self.name,
            model=self._model,
            usage=usage,
            latency_ms=elapsed,
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamChunk]:
        import asyncio as _asyncio
        client = self._get_client()
        contents = [m.content for m in request.messages if m.role.value != "system"] or [
            request.messages[-1].content
        ]

        try:
            async for chunk in _asyncio.wait_for(
                client.aio.models.generate_content_stream(
                    model=request.model or self._model,
                    contents=contents,
                    config=self._build_config(request),
                ),
                timeout=self._timeout,
            ):
                yield StreamChunk(delta=chunk.text or "", is_final=False)
            yield StreamChunk(delta="", is_final=True)
        except Exception as exc:
            raise LLMErrorMapper.map(self.name, exc) from exc

    async def close(self) -> None:
        self._client = None

    async def health_check(self) -> bool:
        try:
            client = self._get_client()
            await client.aio.models.list()
            return True
        except Exception:
            return False


# ─── Anthropic ─────────────────────────────────────────────────────────────────

class AnthropicProvider(ILLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str, temperature: float,
                 max_tokens: int, timeout: float) -> None:
        self._api_key = api_key
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._client: Any = None

    def _get_client(self):
        if self._client is None:
            try:
                from anthropic import AsyncAnthropic
            except ImportError as exc:
                raise ConfigurationError(
                    f"{self.name}: `pip install anthropic` required"
                ) from exc
            self._client = AsyncAnthropic(api_key=self._api_key, timeout=self._timeout)
        return self._client

    async def complete(self, request: LLMRequest) -> Completion:
        client = self._get_client()
        started = time.perf_counter()

        system = next(
            (m.content for m in request.messages if m.role.value == "system"), None
        )
        messages = [
            {"role": m.role.value, "content": m.content}
            for m in request.messages
            if m.role.value != "system"
        ]

        try:
            resp = await client.messages.create(
                model=request.model or self._model,
                system=system or "",
                messages=messages,
                temperature=request.temperature if request.temperature is not None else self._temperature,
                max_tokens=request.max_tokens if request.max_tokens is not None else self._max_tokens,
            )
        except Exception as exc:
            raise LLMErrorMapper.map(self.name, exc) from exc

        elapsed = (time.perf_counter() - started) * 1000
        text = "".join(
            block.text for block in resp.content if getattr(block, "type", "") == "text"
        )

        return Completion(
            text=text,
            provider=self.name,
            model=self._model,
            usage=TokenUsage(
                prompt_tokens=resp.usage.input_tokens,
                completion_tokens=resp.usage.output_tokens,
            ),
            finish_reason=FinishReason.STOP if resp.stop_reason == "end_turn" else FinishReason.LENGTH,
            latency_ms=elapsed,
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamChunk]:
        client = self._get_client()
        system = next(
            (m.content for m in request.messages if m.role.value == "system"), None
        )
        messages = [
            {"role": m.role.value, "content": m.content}
            for m in request.messages
            if m.role.value != "system"
        ]

        try:
            async with client.messages.stream(
                model=request.model or self._model,
                system=system or "",
                messages=messages,
                temperature=request.temperature if request.temperature is not None else self._temperature,
                max_tokens=request.max_tokens if request.max_tokens is not None else self._max_tokens,
            ) as stream:
                async for text in stream.text_stream:
                    yield StreamChunk(delta=text, is_final=False)
                final = await stream.get_final_message()
                yield StreamChunk(
                    delta="",
                    is_final=True,
                    usage=TokenUsage(
                        prompt_tokens=final.usage.input_tokens,
                        completion_tokens=final.usage.output_tokens,
                    ),
                )
        except Exception as exc:
            raise LLMErrorMapper.map(self.name, exc) from exc

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    async def health_check(self) -> bool:
        try:
            client = self._get_client()
            await client.models.list()
            return True
        except Exception:
            return False


# ─── Factory ───────────────────────────────────────────────────────────────────

def build_provider(provider: LLMProvider, settings: Settings) -> ILLMProvider:
    """Settings → concrete ILLMProvider instance."""
    model = settings.llm_model
    temperature = settings.llm_temperature
    max_tokens = settings.llm_max_tokens
    timeout = settings.llm_timeout
    base_url = settings.llm_base_url

    match provider:
        case LLMProvider.OPENAI:
            return OpenAIProvider(
                settings.llm_api_key.get_secret_value(),
                base_url, model, temperature, max_tokens, timeout,
            )
        case LLMProvider.OPENROUTER:
            return OpenRouterProvider(
                settings.openrouter_api_key.get_secret_value(),
                base_url or "https://openrouter.ai/api/v1",
                settings.llm_fallback_models.get("openrouter", model),
                temperature, max_tokens, timeout,
            )
        case LLMProvider.VERCEL:
            return VercelAIProvider(
                settings.vercel_ai_api_key.get_secret_value(),
                base_url, model, temperature, max_tokens, timeout,
            )
        case LLMProvider.GEMINI:
            return GeminiProvider(
                settings.gemini_api_key.get_secret_value(),
                settings.llm_fallback_models.get("gemini", model),
                temperature, max_tokens, timeout,
            )
        case LLMProvider.ANTHROPIC:
            return AnthropicProvider(
                settings.anthropic_api_key.get_secret_value(),
                settings.llm_fallback_models.get("anthropic", model),
                temperature, max_tokens, timeout,
            )
        case LLMProvider.OLLAMA:
            return OllamaProvider(
                model, temperature, max_tokens, timeout, base_url,
            )
    raise ConfigurationError(f"Unsupported provider: {provider}")  # pragma: no cover   