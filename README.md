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
(aegis-rag-platform) imranali@Imrans-MacBook-Air Multi_agents_project % tree
.
├── Dockerfile
├── Makefile
├── README.md
├── alembic
├── docker-compose.yml
├── docs
│   ├── API.md
│   ├── ARCHITECTURE.md
│   ├── CONTRIBUTING.md
│   ├── DIAGRAMS.md
│   └── SETUP.md
├── pyproject.toml
├── scripts
│   └── manage.py
├── setup.sh
├── src
│   └── aegis_rag
│       ├── __init__.py
│       ├── api
│       │   ├── __init__.py
│       │   ├── main.py
│       │   ├── middleware
│       │   │   ├── __init__.py
│       │   │   ├── auth.py
│       │   │   └── rate_limit.py
│       │   ├── static
│       │   └── v1
│       │       ├── __init__.py
│       │       ├── router.py
│       │       └── routers
│       │           └── __init__.py
│       ├── application
│       │   ├── __init__.py
│       │   ├── dto
│       │   │   └── __init__.py
│       │   ├── prompts
│       │   │   └── __init__.py
│       │   └── services
│       │       ├── __init__.py
│       │       └── pipeline
│       │           ├── __init__.py
│       │           └── nodes
│       │               └── __init__.py
│       ├── core
│       │   ├── __init__.py
│       │   ├── cache.py
│       │   ├── config
│       │   │   ├── __init__.py
│       │   │   ├── base.py
│       │   │   ├── database.py
│       │   │   ├── embedding.py
│       │   │   ├── guardrails.py
│       │   │   ├── llm.py
│       │   │   ├── sources.py
│       │   │   ├── types.py
│       │   │   └── vector_store.py
│       │   ├── config.py
│       │   ├── exceptions.py
│       │   └── security.py
│       ├── domain
│       │   ├── __init__.py
│       │   ├── entities
│       │   │   └── __init__.py
│       │   └── interfaces
│       │       ├── __init__.py
│       │       └── llm.py
│       ├── evaluation
│       │   ├── __init__.py
│       │   ├── golden_set
│       │   ├── metrics.py
│       │   └── reports
│       ├── infrastructure
│       │   ├── __init__.py
│       │   ├── cache
│       │   │   └── __init__.py
│       │   ├── database
│       │   │   ├── __init__.py
│       │   │   └── repositories
│       │   │       └── __init__.py
│       │   ├── embeddings
│       │   │   └── __init__.py
│       │   ├── extractors
│       │   │   └── __init__.py
│       │   ├── guardrails
│       │   │   └── __init__.py
│       │   ├── llm
│       │   │   ├── __init__.py
│       │   │   ├── base.py
│       │   │   ├── gateway.py
│       │   │   └── providers.py
│       │   ├── storage
│       │   │   └── __init__.py
│       │   └── vector_store
│       │       └── __init__.py
│       ├── observability
│       │   ├── __init__.py
│       │   ├── metrics.py
│       │   └── tracing.py
│       └── worker
│           ├── __init__.py
│           ├── queues.py
│           └── tasks.py
├── tests
│   ├── __init__.py
│   ├── conftest.py
│   ├── e2e
│   │   └── __init__.py
│   ├── eval
│   │   └── __init__.py
│   ├── fixtures
│   │   └── __init__.py
│   ├── integration
│   │   ├── __init__.py
│   │   └── api
│   │       └── __init__.py
│   └── unit
│       ├── __init__.py
│       ├── application
│       │   └── __init__.py
│       ├── core
│       │   ├── __init__.py
│       │   └── test_llm_gateway.py
│       └── infrastructure
│           └── __init__.py
└── uv.lock

47 directories, 79 files
(aegis-rag-platform) imranali@Imrans-MacBook-Air Multi_agents_project % 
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
- TODO: add audit logging, PII redaction, and SOC 2 evidence collection,Just getting start omly applied llm
