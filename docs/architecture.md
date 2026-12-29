# Architecture

## Overview

Aegis RAG follows **hexagonal architecture** (ports & adapters):

- **Domain** (`src/aegis_rag/domain/`) — pure business rules, no I/O, no framework imports.
- **Application** (`src/aegis_rag/application/`) — use-case orchestration; depends on domain ports only.
- **Infrastructure** (`src/aegis_rag/infrastructure/`) — concrete adapters (LLM SDKs, vector stores, DB, sources).
- **Core** (`src/aegis_rag/core/`) — cross-cutting: config, exceptions, shared types.

## Dependency Rule

```
Infrastructure → Domain ← Application
                      ↑
                    Core (config, exceptions)
```

Infrastructure **implements** domain ports. Application **consumes** domain ports.
Domain depends on **nothing** outside `core/`.

## LLM Gateway

The `LLMGateway` (infrastructure) wraps the `ILLMProvider` port with:

1. **Retry** — up to `llm_max_retries` per provider, exponential backoff (`llm_retry_backoff * 2^attempt`).
2. **Fallback** — ordered list from `llm_fallbacks`; each can have a model override via `llm_fallback_models`.
3. **Non-retryable short-circuit** — `LLMAuthError` skips immediately.

## Configuration

Pydantic-settings v2 with nested composition:

```
AEGIS_LLM__PROVIDER=openai
AEGIS_LLM__MODEL=gpt-4o
AEGIS_DATABASE__URL=postgresql+asyncpg://localhost/aegis
```

Singleton via `get_settings()` (`lru_cache`).

## > TODO: Document the RAG pipeline stages (chunking → embedding → retrieval → rerank → generation)
