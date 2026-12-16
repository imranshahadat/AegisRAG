# AegisRAG

**A guarded, production-grade Retrieval-Augmented Generation platform.**
FastAPI · LangGraph · PostgreSQL (Neon) · Redis/ARQ · Pinecone · S3 · OpenAI · Docker

AegisRAG (*aegis* = shield) is a clean-room rebuild of the `guarded-rag-platform`
project. Every document is grounded with citations, every prompt and answer passes
through a configurable guardrail chain (PII, prompt injection, toxicity, system-prompt
leak), and every architectural mistake that plagued the first repository is fixed at
the structure level — before a single feature is written.

---

## Highlights

- **Guarded pipeline** — LangGraph state machine: route → guard → retrieve → validate evidence → generate (no evidence? no answer).
- **Layered architecture** — `api` / `application` / `domain` / `infrastructure`; nothing imports upward except `domain`.
- **Single dependency source** — `pyproject.toml` only. No `requirements.txt` drifting out of sync.
- **Modern, maintained auth** — PyJWT + pwdlib.
- **Real background jobs** — ARQ worker with persisted failure status.
- **Full local stack** — one command (`./setup.sh dev` or `make docker-up`) boots API + worker + Redis.
- **Secret hygiene** — `.env.example` ships placeholders only; pre-commit `detect-private-key` blocks leaks.

## Quick start

### Option A: Setup script (recommended)

```bash
cp .env.example .env          # fill in your keys
./setup.sh dev                # venv + deps + Redis + migrations (local)
# or
sudo ./setup.sh server        # fresh Ubuntu VPS: Docker + build + run   

Other entry points:

```bash
make setup                    # venv + install + git hooks
make redis-up                 # Redis via docker compose (Postgres is Neon, external)
make migrate                  # apply Alembic migrations to Neon
make run                      # API on http://localhost:8000
make help                     # list all targets
make check                    # lint + strict types
make test-cov                 # tests with coverage gate (80%)
make docker-up                # full stack in containers (api + worker + redis)
make token role=admin user=me # mint a dev JWT   
```

```bash

make help                     # list all targets
make check                    # lint + strict types
make test-cov                 # tests with coverage gate (80%)
make docker-up                # full stack in containers (api + worker + redis)
make token role=admin user=me # mint a dev JWT   

```

## Project layout

```
(aegis-rag-platform) imranali@Imrans-MacBook-Air Multi_agents_project % tree
.
├── Dockerfile
├── Makefile
├── README.md
├── alembic
├── docker-compose.yml
├── docs
│   ├── architecture.md
│   └── legacy-bugs-and-fixes.md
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
│       │   ├── config.py
│       │   ├── exceptions.py
│       │   └── security.py
│       ├── domain
│       │   ├── __init__.py
│       │   ├── entities
│       │   │   └── __init__.py
│       │   └── interfaces
│       │       └── __init__.py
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
│       │   │   └── __init__.py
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
│       │   └── __init__.py
│       └── infrastructure
│           └── __init__.py
└── uv.lock

46 directories, 62 files
(aegis-rag-platform) imranali@Imrans-MacBook-Air Multi_agents_project % 
```

## Dependencies at a glance

| Concern | Library |
|---|---|
| Web framework / server | `fastapi`, `uvicorn[standard]`, `python-multipart` |
| Database | `sqlalchemy[asyncio]`, `asyncpg`, `alembic` |
| Settings | `pydantic`, `pydantic-settings`, `python-dotenv` |
| Auth | `pyjwt[crypto]`, `pwdlib[argon2]` |
| Rate limiting | `slowapi` |
| Storage / vector | `boto3`, `pinecone` |
| LLM / orchestration | `langchain-core`, `langchain-openai`, `langgraph` |
| Extraction | `pypdf`, `python-docx` |
| Jobs / cache | `arq`, `redis` |
| HTTP client / templates | `httpx`, `jinja2` |
| Dev | `ruff`, `mypy`, `pre-commit`, `pip-audit` |
| Test | `pytest`, `pytest-asyncio`, `pytest-cov`, `fakeredis` |

## Rules of the codebase

1. Dependencies point **inward only**: `api → application → domain ← infrastructure`.
2. `domain/` imports nothing from other layers; `infrastructure/` implements its interfaces.
3. Any new dependency goes in `pyproject.toml` — never a second manifest.
4. Any new developer task goes in the `Makefile` — never a new shell script in the root.
5. Any schema change goes through `make migrate-new` — never raw SQL in `scripts/`.
6. Root directory stays clean: manifests and entrypoints only.

## License

Apache-2.0 — same as the original project.
