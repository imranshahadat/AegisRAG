"""
# src/aegis_rag/infrastructure/llm/base.py

Concrete adapter base for LLM providers.

SOLID (SRP):
  - `Completion`     — result DTO (frozen dataclass implementing LLMResponse)
  - `LLMErrorMapper` — the only place that knows how SDK errors map to our
                        exception hierarchy
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aegis_rag.core.exceptions import (
    LLMAuthError,
    LLMError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from aegis_rag.domain.interfaces.llm import (
    FinishReason,
    LLMResponse,
    StreamChunk,
    TokenUsage,
)


# ─── Result DTO ────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class Completion(LLMResponse):
    """Immutable result returned by every provider adapter."""

    text: str
    provider: str
    model: str
    usage: TokenUsage = TokenUsage()
    finish_reason: FinishReason = FinishReason.STOP
    latency_ms: float = 0.0
    cost_usd: float | None = None
    raw: dict[str, Any] | None = None

    def __repr__(self) -> str:
        return (
            f"Completion(provider={self.provider!r}, model={self.model!r}, "
            f"tokens={self.usage.total}, latency={self.latency_ms:.0f}ms, "
            f"text={self.text[:60]!r}...)"
        )


# ─── Error mapping ─────────────────────────────────────────────────────────────

class LLMErrorMapper:
    """SRP: translate SDK/HTTP errors into our exception hierarchy.

    Classification drives retry policy in the gateway:
      - rate limit  → retry with backoff
      - auth        → skip immediately (no point retrying a bad key)
      - timeout     → retry
      - other       → retry
    """

    _RATE_LIMIT_STATUS = 429
    _AUTH_STATUSES = (401, 403)
    _TIMEOUT_STATUS = 408

    @classmethod
    def map(cls, provider: str, exc: Exception) -> LLMError:
        status = (
            getattr(exc, "status_code", None)
            or getattr(getattr(exc, "response", None), "status_code", None)
        )
        name = type(exc).__name__.lower()
        msg = str(exc)

        if status == cls._RATE_LIMIT_STATUS or "ratelimit" in name or "rate_limit" in name:
            return LLMRateLimitError(f"{provider}: rate limited — {msg}")
        if status in cls._AUTH_STATUSES or "auth" in name or "permission" in name:
            return LLMAuthError(f"{provider}: auth failed — {msg}")
        if "timeout" in name or "timedout" in name or status == cls._TIMEOUT_STATUS:
            return LLMTimeoutError(f"{provider}: timed out — {msg}")
        return LLMError(f"{provider}: {type(exc).__name__}: {msg}")


# Convenience alias (backward-compat with existing imports)
map_provider_error = LLMErrorMapper.map   