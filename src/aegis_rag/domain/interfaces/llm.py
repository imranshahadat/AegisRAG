"""
# src/aegis_rag/domain/interfaces/llm.py

Domain port for LLM providers.
Infrastructure adapters implement ILLMProvider; application services depend
only on this module.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

__all__ = [
    "Role",
    "Message",
    "FinishReason",
    "TokenUsage",
    "LLMRequest",
    "LLMResponse",
    "StreamChunk",
    "ILLMProvider",
]


# ─── Input types ────────────────────────────────────────────────────────────────

class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass(frozen=True, slots=True)
class Message:
    """A single chat message. Immutable — safe to share across retries."""
    role: Role
    content: str
    name: str | None = None          # e.g. tool name for Role.TOOL


class FinishReason(str, Enum):
    STOP = "stop"
    LENGTH = "length"
    TOOL_CALLS = "tool_calls"
    CONTENT_FILTER = "content_filter"
    UNKNOWN = "unknown"


# ─── Output types ───────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(frozen=True, slots=True)
class LLMResponse:
    """Immutable result returned by every provider adapter."""
    text: str
    provider: str
    model: str
    usage: TokenUsage = TokenUsage()
    finish_reason: FinishReason = FinishReason.STOP
    latency_ms: float = 0.0
    cost_usd: float | None = None
    raw: dict[str, Any] | None = None          # provider-specific extras
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def tokens_used(self) -> int | None:
        """Backward-compat: total tokens or None if unavailable."""
        return self.usage.total if self.usage.total > 0 else None


@dataclass(frozen=True, slots=True)
class StreamChunk:
    """One incremental piece of a streamed response."""
    delta: str
    is_final: bool = False
    finish_reason: FinishReason | None = None
    usage: TokenUsage | None = None            # only on the final chunk


# ─── Request ────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True)
class LLMRequest:
    """Everything the caller wants to give to the LLM."""
    messages: tuple[Message, ...]              # full conversation history
    model: str | None = None                   # override default model
    temperature: float | None = None
    max_tokens: int | None = None
    top_p: float | None = None
    stop: tuple[str, ...] | None = None
    response_format: dict[str, Any] | None = None   # e.g. {"type": "json_object"}
    tools: list[dict[str, Any]] | None = None       # function/tool definitions
    metadata: dict[str, Any] = field(default_factory=dict)

    # ── Convenience constructors ──────────────────────────────────────────

    @classmethod
    def simple(cls, prompt: str, *, system: str | None = None, **kwargs) -> LLMRequest:
        """Quick single-turn request from a plain string."""
        msgs: list[Message] = []
        if system:
            msgs.append(Message(role=Role.SYSTEM, content=system))
        msgs.append(Message(role=Role.USER, content=prompt))
        return cls(messages=tuple(msgs), **kwargs)


# ─── Port (interface) ───────────────────────────────────────────────────────────

class ILLMProvider(ABC):
    """A port — the domain knows nothing about httpx, OpenAI SDK, or Gemini SDK.

    Dependency rule:
        infrastructure/llm/* implements this;
        application services depend only on this interface.

    Why ABC over Protocol:
        - Instantiation without implementing `complete()` raises TypeError
          immediately (at import / DI-container time), not silently at runtime.
        - Adding a new abstract method here breaks every adapter at import time.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier, e.g. 'openai', 'gemini', 'openrouter'."""

    # ── Core operations ────────────────────────────────────────────────────

    @abstractmethod
    async def complete(self, request: LLMRequest) -> LLMResponse:
        """One-shot (non-streaming) completion.

        Raises:
            core.exceptions.LLMError or a subclass on any failure.
        """
        ...

    @abstractmethod
    def stream(self, request: LLMRequest) -> AsyncIterator[StreamChunk]:
        """Token-by-token streaming. Must yield at least one final chunk
        with `is_final=True` and `usage` populated."""
        ...

    # ── Lifecycle ──────────────────────────────────────────────────────────

    async def close(self) -> None:
        """Release underlying HTTP client / SDK resources.

        Default no-op; override if the adapter holds a connection pool.
        """

    async def __aenter__(self) -> ILLMProvider:
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    # ── Observability ──────────────────────────────────────────────────────

    async def health_check(self) -> bool:
        """Return True if the provider is reachable and authed.

        Default: True (assume healthy). Override for real probes.
        """
        return True   