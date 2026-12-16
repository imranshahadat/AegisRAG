# Legacy Bugs & Fixes — AegisRAG Blueprint

This document is the contract between the old repository (`guarded-rag-platform-`)
and its clean-room rebuild (AegisRAG). It lists every defect observed in the old
project — structural, tooling, security and operational — and the concrete fix
baked into the new layout, tooling and automation so the same class of bug cannot
silently come back.

Each fix is **structural**: enforced by a file layout, a config, a Makefile
target, or a CI job — not by developer memory.

---

## 1. Dependency management

| Legacy defect | Fix |
|---|---|
| `requirements.txt` and `pyproject.toml` both existed and **diverged** — requirements.txt listed `psycopg[binary,pool]`, `glassflow-rius`, `mlflow` (not in pyproject), while missing `sqlalchemy`, `asyncpg`, `alembic`, `python-jose`, `passlib`, `slowapi`, `langchain-core`, `arq`, `redis` | Exactly one manifest: `pyproject.toml`. No requirements.txt exists; CI `docker build` + `pip-audit` jobs fail the PR if install is incomplete |
| Dockerfile installed **from requirements.txt** — so the image was missing the ORM, the migration tool and all auth libraries and could not run | Dockerfile installs the project itself from `pyproject.toml` (`pip install --prefix=/install .`) |
| Project named `Project5` in metadata | Real name, version, description, authors in `[project]` |

## 2. Container & runtime

| Legacy defect | Fix |
|---|---|
| `python:3.14-slim` image while `requires-python >=3.12,<3.13` — the image could not even install the project | Python pinned to 3.12 in Dockerfile, `pyproject.toml` and CI matrix — one version everywhere |
| Single-stage image carrying `build-essential` and `libpq-dev` forever | Multi-stage build; toolchain stays in the builder stage |
| Compose shipped only the API service — no Postgres, no Redis, although `arq`/`redis` were dependencies | Full stack: `api`, `worker`, `postgres`, `redis` with healthchecks and `depends_on: service_healthy` |
| Compose hard-required `.env` (`env_file: - .env` crashes if missing) | `required: false` env_file + sane local defaults; production secrets still come from the environment |
| No worker service at all — ingestion ran as fire-and-forget FastAPI background tasks (doc 03: failures were **silent**) | Dedicated `worker` service running ARQ; job failures are persisted to the document row (`status=failed` + error message) |
| Migrations applied by scripts at container start (race conditions on multi-replica deploys) | Migrations never run at boot; `make migrate` is an explicit, atomic pre-deploy step |

## 3. Repo hygiene

| Legacy defect | Fix |
|---|---|
| Stray files in root: `Nested_Floder.py`, `Neon DB.session.sql` (space in name), `test_upload.txt` | Root contains only manifests and entrypoints; the .dockerignore/.gitignore keep scratch files out; CI lint covers `src tests scripts` so root modules can't creep back |
| 15 unrelated scripts in `scripts/`, including `dignose.py` (typo), `migrate_add_metadata.sql` (raw SQL), duplicated smoke runners | One `scripts/manage.py` CLI with subcommands (`token`, `reload-config`, `smoke`); smoke checks live in `make test` / pytest |
| `test/` as the test directory — shadows the stdlib `test` package and breaks tooling | `tests/` + `pythonpath = ["src"]` in pytest config |
| Migrations split across `alembic/`, `alembic.ini`, `scripts/*.sql` and `db/reference_schema.sql` | One migration home: `migrations/` with `script_location = migrations` |
| Docs referenced files that don't exist (`docs/08_modern_pyproject_toml.md` vs actual `08_pyproject_toml.md`; `tests/test_frontend_contract.py` vs actual `test/` dir) | Docs live in `docs/`, links verified in review; the blueprint document (this file) is the single list of truth |
| No CHANGELOG | Releases tagged `v*.*.*` produce GitHub Releases with generated notes (release.yml) |

## 4. Security

| Legacy defect | Fix |
|---|---|
| `example.env` committed a **real-looking AWS secret key** (`AWS_SECRET_ACCESS_KEY="/3BBJnvtR"`) | `.env.example` placeholders only; `detect-private-key` pre-commit hook + the rule "never commit .env" in `.gitignore`; rotate that leaked key immediately |
| Unmaintained auth stack: `python-jose` (CVE-2024-33663/33664) and `passlib` (breaks with bcrypt≥4.1) | `pyjwt[crypto]` + `pwdlib[argon2]`; `pip-audit --strict` in CI blocks vulnerable deps |
| CORS wildcard (legacy doc 05 describes the fix, but config was unmanaged) | `CORS_ORIGINS` env var, explicit origins, no `*` |
| Health endpoint path inconsistent between compose healthcheck (`/health`) and the documented prefix (`/api/v1/health`) | One canonical path `/api/v1/health` used by compose, docs and CI smoke checks |
| No non-root hardening beyond useradd | Dedicated UID 10001, exec-form CMD so SIGTERM reaches uvicorn for graceful shutdown |

## 5. Configuration & caching

| Legacy defect | Fix |
|---|---|
| `lru_cache` on settings/clients with no invalidation → stale credentials, memory growth (legacy doc 06) | Central cache registry in `core/cache.py` with explicit invalidation; admin `reload-config` maps to `make`/CLI, cache is cleared in tests via fixtures |
| `example.env` carried live endpoint values (Neon URL, bucket names) | Template values only; every real value enters via the environment |

## 6. Tooling

| Legacy defect | Fix |
|---|---|
| No CI at all — nothing ran lint/tests on push | `ci.yml`: ruff (lint+format check), mypy strict, pytest+coverage≥80, pip-audit, docker build |
| No release automation | `release.yml`: multi-arch build pushed to GHCR on `v*.*.*` tags with release notes |
| 321-line `run.sh` bash menu — unmaintainable, no tab completion, mixed concerns | `Makefile` with 20 self-documenting targets (`make help`) |
| Coverage forced on every pytest run via `addopts` | Coverage opt-in (`make test-cov`); plain `pytest` stays fast |

## 7. Architecture

| Legacy defect | Fix |
|---|---|
| Package imported as generic `app` under `src/` | Unique import name `aegis_rag` (installable, no shadowing) |
| `application/services` directly imported infrastructure factories (hidden coupling) | Ports & adapters: `domain/interfaces/` defines ports; `application` depends on interfaces only; `infrastructure/` implements them; DI wires everything at the API boundary |
| "domains" layer that was actually just infrastructure + interfaces mixed | Honest four-layer split: `api / application / domain / infrastructure` with a one-way dependency rule enforced in review (ADR-002) |
| Guardrail runner, factories and providers all in one sprawling tree | `infrastructure/guardrails/` is self-contained: runner + one file per rail, composed via config (`INPUT_GUARDS`, `OUTPUT_GUARDS`) |

---

## How a fix becomes "structural"

A fix counts as structural only if one of these enforces it:

1. **A file/path decision** — e.g. no `requirements.txt` can exist to drift.
2. **A tool config** — e.g. pytest `pythonpath`, ruff `src`, mypy strict.
3. **A Makefile target** — e.g. `make migrate-new` instead of hand-written SQL.
4. **A CI job** — e.g. pip-audit fails the build on a CVE.
5. **A pre-commit hook** — e.g. private-key detection before the commit lands.

If a future change needs a sixth bullet ("developer remembers to..."), it is not done yet.
