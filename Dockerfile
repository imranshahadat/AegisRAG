# ============================================================================
# AegisRAG – Production image (multi-stage)
# Postgres = Neon (external). Pinecone = cloud. S3 = AWS.
# ============================================================================

# --- Stage 1: builder -------------------------------------------------------
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ ./src/

RUN pip install --prefix=/install --no-cache-dir .

# --- Stage 2: runtime -------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY src/ ./src/
COPY alembic.ini ./
COPY migrations/ ./migrations/

USER appuser

EXPOSE 8000

CMD ["uvicorn", "aegis_rag.api.main:app", "--host", "0.0.0.0", "--port", "8000"]   