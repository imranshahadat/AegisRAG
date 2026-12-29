# API Reference

> TODO: Generate from FastAPI OpenAPI spec once the HTTP layer is implemented.

## Core Domain Types

| Type | Module | Purpose |
|------|--------|---------|
| `LLMRequest` | `domain.interfaces.llm` | Multi-turn input (messages, model, temp, max_tokens, tools) |
| `LLMResponse` | `domain.interfaces.llm` | Immutable result (text, usage, finish_reason, latency) |
| `StreamChunk` | `domain.interfaces.llm` | Incremental token for streaming |
| `TokenUsage` | `domain.interfaces.llm` | prompt + completion token counts |
| `ILLMProvider` | `domain.interfaces.llm` | Port: `complete()`, `stream()`, `close()`, `health_check()` |

## Infrastructure

| Class | Module | Role |
|-------|--------|------|
| `LLMGateway` | `infrastructure.llm.gateway` | Retry + fallback orchestrator |
| `Completion` | `infrastructure.llm.base` | Concrete `LLMResponse` |
| `LLMErrorMapper` | `infrastructure.llm.base` | SDK error → exception hierarchy |
| `build_provider` | `infrastructure.llm.providers` | Factory: `Settings` → adapter |

## Exceptions

| Exception | Retryable | Meaning |
|-----------|-----------|---------|
| `LLMError` | Yes | Generic provider failure |
| `LLMRateLimitError` | Yes (backoff) | 429 / rate limit |
| `LLMTimeoutError` | Yes | 408 / timeout |
| `LLMAuthError` | **No** | 401 / 403 |
| `LLMAllProvidersFailedError` | — | Exhausted entire chain |
| `ConfigurationError` | — | Missing dep / bad config |

## > TODO: HTTP endpoint reference (once FastAPI routes are added)
