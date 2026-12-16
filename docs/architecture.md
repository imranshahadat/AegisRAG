# AegisRAG Architecture

## The four layers

```
        ┌─────────────────────────────────────────────────┐
        │  HTTP / WebSocket clients                        │
        └───────────────────────┬─────────────────────────┘
                                │
┌───────────────────────────────▼────────────────────────────────┐
│  api            FastAPI app factory, routers, middleware,      │
│  (src/aegis_rag/api)  CORS, rate limiting, auth dependencies   │
└───────────────────────────────┬────────────────────────────────┘
                                │ calls (DTOs only)
┌───────────────────────────────▼────────────────────────────────┐
│  application    use cases: chat, ingestion, pipeline graph      │
│  (src/aegis_rag/application)  orchestrates ports, zero infra    │
└───────────────┬───────────────────────────┬────────────────────┘
                │ depends on                 │ depends on
┌───────────────▼───────────┐   ┌────────────▼─────────────────────┐
│  domain                   │◄──┤  infrastructure                   │
│  entities + interfaces    │   │  adapters implementing the ports:│
│  (pure Python, no I/O)    │   │  postgres, pinecone, s3, llm,     │
│  (src/aegis_rag/domain)   │   │  embeddings, guardrails, redis    │
└───────────────────────────┘   │  (src/aegis_rag/infrastructure)  │
                                └───────────────────────────────────┘
```

**The one rule:** dependencies point inward. `api → application → domain ← infrastructure`.
`domain` imports nothing from other layers; `infrastructure` implements `domain` interfaces.
A violation is visible in the import line and gets caught in code review and ADR checks.

## The guarded RAG pipeline (LangGraph)

```
        user question
             │
             ▼
      ┌────────────┐   blocked      ┌──────────────┐
      │  routing   ├───────────────►│ input guards │──► 400 reject
      │  (rewrite) │                │ pii · injection│
      └─────┬──────┘                │ · toxicity    │
            │ pass                  └──────────────┘
            ▼
      ┌────────────┐
      │  retrieve  │  pinecone hybrid search, tenant filter
      └─────┬──────┘
            ▼
      ┌────────────┐  no usable      ┌────────────┐
      │  validate  ├────chunks──────►│ no_evidence │──► refusal message
      │  evidence  │  below threshold└────────────┘
      └─────┬──────┘
            │ grounded
            ▼
      ┌────────────┐
      │  generate  │  LLM with citations
      └─────┬──────┘
            ▼
      ┌────────────┐   leak/pii      ┌──────────────┐
      │ output     ├────────────────►│  422 scrubbed │
      │ guards     │  detected      └──────────────┘
      └─────┬──────┘
            ▼
      grounded answer + citations + guardrail audit log
```

Every hop is a LangGraph node in `application/services/pipeline/nodes/`;
guardrails are pluggable, configured by `INPUT_GUARDS` / `OUTPUT_GUARDS`.

## Data flow at runtime

1. `POST /api/v1/documents` — upload → S3 → enqueue ARQ job → status `queued`.
2. Worker: extract (pypdf/python-docx) → chunk → embed → upsert Pinecone (tenant-tagged) → status `ready` (or `failed` + reason, visible via `GET /documents/{id}`).
3. `POST /api/v1/chat` — pipeline runs: guards → retrieve → validate → generate → guards → answer with citations; guardrail decisions logged to Postgres.
4. Everything below `api/` is framework-agnostic and unit-testable with fakes.

## Local runtime topology

```
docker compose up
├── api       :8000 ── uvicorn (FastAPI)
├── worker   ── ARQ worker (ingestion / embedding jobs)
├── postgres :5432 ── users, documents, chat history, guardrail logs
└── redis    :6379 ── ARQ queue + rate-limiter backend
                 ↑
        hosted: Pinecone (vectors), S3 (raw files), LLM gateway
```

## Where things go (putting a file in the wrong place is the bug)

| New code is... | It lives in... |
|---|---|
| An endpoint, middleware, auth dependency | `api/v1/` or `api/` |
| A use case / orchestration step | `application/services/` |
| A pipeline node | `application/services/pipeline/nodes/` |
| A business concept or rule | `domain/entities/` |
| A port another layer may call | `domain/interfaces/` |
| A concrete adapter (db, cloud, ML) | `infrastructure/<adapter>/` |
| A schema change | `make migrate-new m="..."` → `migrations/versions/` |
| A dev/ops task | a `Makefile` target (not a new root script) |
| A new dependency | `pyproject.toml` (nowhere else) |

## Decisions to record (ADR starter list)

- **ADR-001 src-layout with unique package name** — installable, shadow-proof, CI-friendly.
- **ADR-002 one-way dependency rule** — the four-layer contract above.
- **ADR-003 asyncpg as the only Postgres driver** — psycopg dropped to avoid driver drift.
- **ADR-004 ARQ over FastAPI background tasks** — persisted failure status, retries, observability.
- **ADR-005 PyJWT + pwdlib over python-jose + passlib** — maintained, CVE-free auth stack.
