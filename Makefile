# ============================================================================
# AegisRAG – Developer Task Runner
# ============================================================================

SHELL := /bin/bash
.DEFAULT_GOAL := help
.PHONY: help install setup format lint typecheck check test test-cov run \
        migrate migrate-new rollback redis-up redis-down docker-build \
        docker-up docker-down docker-logs token audit clean

# --- Config -----------------------------------------------------------------
PY      := python3
VENV    := .venv
PIP     := $(VENV)/bin/pip
PYTHON  := $(VENV)/bin/python
MANAGE  := $(PYTHON) -m scripts.manage
ALEMBIC := $(VENV)/bin/alembic
UVICORN := $(VENV)/bin/uvicorn

##@ Setup
help: ## Show this help (default target)
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

setup: ## One-shot bootstrap: venv, install, git hooks
	$(PY) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev,test]"
	$(VENV)/bin/pre-commit install
	@echo "✓ Setup complete. Copy .env.example → .env, fill in secrets, then: make redis-up && make migrate"

install: ## Install/refresh dependencies only
	$(PIP) install -e ".[dev,test]"

##@ Quality
format: ## Auto-format code with ruff
	$(VENV)/bin/ruff format src tests scripts
	$(VENV)/bin/ruff check --fix src tests scripts

lint: ## Lint (ruff check)
	$(VENV)/bin/ruff check src tests scripts

typecheck: ## Static type checking (mypy strict)
	$(VENV)/bin/mypy src

check: lint typecheck ## Full pre-push gate: lint + types

audit: ## Scan dependencies for known CVEs (pip-audit)
	$(VENV)/bin/pip-audit --strict

##@ Tests
test: ## Run the test suite (fast, no coverage)
	$(VENV)/bin/pytest

test-cov: ## Run tests with coverage report (fails under 80%)
	$(VENV)/bin/pytest --cov --cov-report=term-missing

##@ Infrastructure (local Redis only; Postgres is Neon)
redis-up: ## Start local Redis for ARQ
	docker compose up -d redis

redis-down: ## Stop local Redis
	docker compose stop redis

##@ Database (Neon via Alembic)
migrate: ## Apply all pending migrations
	$(ALEMBIC) upgrade head

migrate-new: ## Create a migration: make migrate-new m="add users table"
	$(ALEMBIC) revision --autogenerate -m "$(m)"

rollback: ## Roll back the last migration
	$(ALEMBIC) downgrade -1

##@ Run
run: ## Start the API locally with auto-reload
	$(UVICORN) aegis_rag.api.main:app --reload --port 8000

##@ Docker
docker-build: ## Build the production image
	docker compose build

docker-up: ## Build & run the full stack (api + worker + redis)
	docker compose up -d --build

docker-down: ## Tear the stack down (keep volumes)
	docker compose down

docker-logs: ## Tail API logs
	docker compose logs -f api

##@ Utilities
token: ## Mint a dev JWT: make token role=admin user=alice
	$(MANAGE) token --role $(or $(role),user) --user $(or $(user),dev@local)

clean: ## Remove caches, build artifacts and the venv
	rm -rf .pytest_cache .mypy_cache .ruff_cache build dist *.egg-info htmlcov .coverage
	@echo "Kept $(VENV). Run 'rm -rf $(VENV)' to remove it too."   