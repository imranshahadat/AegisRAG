# Aegis RAG Platform

Aegis RAG is a production-grade Retrieval-Augmented Generation (RAG) platform
built on a hexagonal (ports & adapters) architecture. It supports multi-provider
LLM routing with automatic retry and fallback, pluggable embedding and vector
store backends, and multi-source document ingestion (S3, Google Drive,
SharePoint, local filesystem, web crawl). The domain layer is fully decoupled
from infrastructure via abstract ports, enabling provider-agnostic application
services and isolated unit testing.

## Repository Structure

```
Multi_agents_project/
├── src/aegis_rag/
│   ├── core/
│   │   ├── config/          # Pydantic-settings composition (LLM, Embedding, VectorStore, DB, Sources, Guardrails)
│   │   │   ├── __init__.py  # Top-level Settings + get_settings() singleton
│   │   │   ├── base.py      # Shared AegisBaseSettings
│   │   │   ├── types.py     # All enums (LLMProvider, EmbeddingProvider, etc.)
│   │   │   ├── llm.py       # LLMConfig
│   │   │   ├── embedding.py # EmbeddingConfig
│   │   │   ├── vector_store.py
│   │   │   ├── database.py
│   │   │   ├── sources.py
│   │   │   └── guardrails.py
│   │   └── exceptions.py    # Exception hierarchy (LLMError, ConfigurationError, etc.)
│   ├── domain/
│   │   └── interfaces/
│   │       └── llm.py       # ILLMProvider port, LLMRequest, LLMResponse, StreamChunk
│   ├── application/         # Use-case services (RAG pipeline, ingestion, query)
│   └── infrastructure/
│       ├── llm/
│       │   ├── base.py      # Completion DTO + LLMErrorMapper
│       │   ├── gateway.py   # LLMGateway (retry, backoff, fallback chain)
│       │   └── providers.py # OpenAI, Gemini, Anthropic, OpenRouter, Vercel, Ollama adapters
│       ├── embeddings/      # Cohere / OpenAI / SudoABC adapters
│       ├── vector_store/    # Qdrant / Pinecone adapters
│       ├── database/        # PostgreSQL (asyncpg) + Redis
│       └── sources/         # S3, GDrive, SharePoint, LocalFS, WebCrawl loaders
├── tests/
│   ├── unit/
│   ├── integration/
│   └── conftest.py
├── docs/                    # See docs/ folder below
├── .env.example
├── pyproject.toml
└── Makefile
```

## Build & Dev Commands

```bash
# Install (editable, with dev extras)
pip install -e ".[dev]"

# Run tests
pytest tests/ -v --tb=short

# Lint + format
ruff check src/ tests/
ruff format src/ tests/

# Type check
mypy src/aegis_rag/

# Run the app (dev)
uvicorn aegis_rag.main:app --reload --port 8000
```

## Architecture

```mermaid
flowchart TB
    subgraph Application
        RAG[RAGService]
        Ingest[IngestionService]
    end

    subgraph Domain
        ILLM[ILLMProvider port]
        IEmbed[EmbeddingProvider port]
        IVS[VectorStore port]
    end

    subgraph Infrastructure
        GW[LLMGateway]
        OA[OpenAI / Gemini / Anthropic / ...]
        EM[Cohere / OpenAI Embedder]
        VS[Qdrant / Pinecone]
        DB[(PostgreSQL)]
        RD[(Redis)]
        SRC[S3 / GDrive / SharePoint / LocalFS]
    end

    RAG --> ILLM
    RAG --> IEmbed
    RAG --> IVS
    Ingest --> SRC
    Ingest --> IEmbed
    Ingest --> IVS

    GW --> ILLM
    GW --> OA
    EM --> IEmbed
    VS --> IVS
    RAG --> DB
    RAG --> RD
```

**Prose:** Application services (`RAGService`, `IngestionService`) depend only on
domain ports. The `LLMGateway` sits between the port and concrete adapters,
adding retry, exponential backoff, and provider fallback. Infrastructure
adapters (OpenAI, Gemini, etc.) implement the ports and are wired via the
`build_provider` factory driven by `Settings`.

## Code Style & Conventions

- **Python ≥ 3.12**, `from __future__ import annotations` in every module
- **Formatting:** `ruff format` (line-length 88)
- **Linting:** `ruff check` with rules `E, F, I, UP, B, S`
- **Type hints:** mandatory on all public signatures; `mypy --strict` on domain + core
- **Naming:** `PascalCase` classes, `snake_case` functions/vars, `UPPER_SNAKE` constants
- **Imports:** absolute (`from aegis_rag.core.config import ...`), never relative outside a package
- **Docstrings:** Google style on public classes/methods

## Testing Strategy

| Layer | Tool | Focus |
|-------|------|-------|
| Unit | `pytest` + `pytest-asyncio` | Domain logic, config validation, error mapping |
| Integration | `pytest` + `respx` (HTTP mock) | Gateway retry/fallback, provider adapters |
| Contract | `pytest` | Port interface compliance (ABC instantiation) |
| E2E | `pytest` + `testcontainers` | Full pipeline with real Qdrant/Postgres |

Target: **≥ 90 %** line coverage on `domain/` and `core/`.

## Security & Compliance

- All secrets use `pydantic.SecretStr` — never logged, never in repr
- `.env` is **never** committed; `.env.example` documents required vars
- API keys scoped per-provider; rotation via env var change + restart
- Guardrails module enforces token limits and blocked-topic filtering
- TODO: add audit logging, PII redaction, and SOC 2 evidence collection
