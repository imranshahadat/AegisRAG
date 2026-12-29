# Setup Guide

## Prerequisites

- Python ≥ 3.12
- [uv](https://docs.astral.sh/uv/) or `pip`
- Docker (for Qdrant, PostgreSQL, Redis in dev)

## 1. Clone & Install

```bash
git clone <repo-url> Multi_agents_project
cd Multi_agents_project
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 2. Environment

```bash
cp .env.example .env
# Edit .env — at minimum set:
#   AEGIS_LLM__PROVIDER
#   AEGIS_LLM__API_KEY
#   AEGIS_EMBEDDING__PROVIDER
#   AEGIS_EMBEDDING__API_KEY
```

## 3. Local Services (Docker Compose)

```bash
docker compose up -d qdrant postgres redis
```

> TODO: provide `docker-compose.yml` with service definitions.

## 4. Run

```bash
# Dev server
uvicorn aegis_rag.main:app --reload --port 8000

# Tests
pytest tests/ -v

# Lint
ruff check src/ && ruff format --check src/
```

## 5. Verify

```bash
python -c "from aegis_rag.core.config import get_settings; s=get_settings(); print(s.llm.provider)"
```
