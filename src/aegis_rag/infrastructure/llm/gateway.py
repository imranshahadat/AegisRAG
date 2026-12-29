"""
# src/aegis_rag/infrastructure/llm/gateway.py

Resilient gateway: primary → retries with exponential backoff → fallbacks.
Policies come from Settings (llm_max_retries, llm_retry_backoff, llm_fallbacks).
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator

from aegis_rag.core.config import LLMProvider, Settings
from aegis_rag.core.exceptions import (
    LLMAllProvidersFailedError,
    LLMAuthError,
    LLMError,
)
from aegis_rag.domain.interfaces.llm import ILLMProvider, LLMRequest, StreamChunk
from aegis_rag.infrastructure.llm.base import Completion
from aegis_rag.infrastructure.llm.providers import build_provider

logger = logging.getLogger(__name__)

_NOT_RETRYABLE = (LLMAuthError,)


class LLMGateway:
    """The single object application services call for generation.

    Usage:
        gateway = LLMGateway(settings)
        resp = await gateway.complete(LLMRequest.simple("hello"))
        async for chunk in gateway.stream(req):
            print(chunk.delta, end="")
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._primary: ILLMProvider = build_provider(settings.llm_provider, settings)
        self._fallbacks: list[ILLMProvider] = self._build_fallbacks(settings)

    # ── Public API ─────────────────────────────────────────────────────────

    async def complete(self, request: LLMRequest) -> Completion:
        """One-shot completion with retry + fallback chain."""
        chain = [self._primary, *self._fallbacks]
        errors: list[str] = []

        for i, provider in enumerate(chain):
            label = provider.name
            if i > 0:
                logger.warning("LLM fallback → %s", label)

            for attempt in range(self._settings.llm_max_retries + 1):
                try:
                    resp = await provider.complete(request)
                    if i > 0:
                        logger.info("LLM succeeded via fallback %s", label)
                    return resp  # type: ignore[return-value]
                except _NOT_RETRYABLE as exc:
                    errors.append(f"{label}: {exc}")
                    logger.error("Non-retryable on %s: %s", label, exc)
                    break
                except LLMError as exc:
                    errors.append(f"{label}[try {attempt + 1}/{self._settings.llm_max_retries + 1}]: {exc}")
                    logger.warning("LLM error on %s (attempt %d): %s", label, attempt + 1, exc)
                    if attempt < self._settings.llm_max_retries:
                        delay = self._settings.llm_retry_backoff * (2 ** attempt)
                        await asyncio.sleep(delay)

        raise LLMAllProvidersFailedError(
            f"All {len(chain)} provider(s) failed:\n  " + "\n  ".join(errors)
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamChunk]:
        """Streaming with fallback (no mid-stream retry — if the primary
        fails before the first chunk, fall through to the next provider)."""
        chain = [self._primary, *self._fallbacks]
        errors: list[str] = []

        for i, provider in enumerate(chain):
            label = provider.name
            if i > 0:
                logger.warning("LLM stream fallback → %s", label)

            try:
                started = False
                async for chunk in provider.stream(request):
                    yield chunk
                    started = True
                return
            except _NOT_RETRYABLE as exc:
                errors.append(f"{label}: {exc}")
                break
            except LLMError as exc:
                if started:
                    # Mid-stream failure — can't safely retry (partial output)
                    logger.error("Mid-stream failure on %s: %s", label, exc)
                    raise
                errors.append(f"{label}: {exc}")
                logger.warning("Stream pre-failure on %s: %s", label, exc)

        raise LLMAllProvidersFailedError(
            f"All {len(chain)} stream provider(s) failed:\n  " + "\n  ".join(errors)
        )

    # ── Lifecycle ──────────────────────────────────────────────────────────

    async def close(self) -> None:
        """Release all provider resources (HTTP clients, etc.)."""
        for p in [self._primary, *self._fallbacks]:
            await p.close()

    async def __aenter__(self) -> LLMGateway:
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    # ── Internal ───────────────────────────────────────────────────────────

    def _build_fallbacks(self, settings: Settings) -> list[ILLMProvider]:
        fallbacks: list[ILLMProvider] = []
        for fb in settings.llm_fallbacks:
            model = settings.llm_fallback_models.get(fb.value)
            if model:
                s = settings.model_copy(update={"llm_model": model})
                fallbacks.append(build_provider(fb, s))
            else:
                fallbacks.append(build_provider(fb, settings))
        return fallbacks   