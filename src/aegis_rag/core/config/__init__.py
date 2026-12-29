"""
Aegis RAG configuration.

Usage:
    from aegis_rag.core.config import get_settings
    settings = get_settings()
    print(settings.llm.model)
"""
from functools import lru_cache
from pydantic import BaseModel, field_validator

from .base import AegisBaseSettings
from .llm import LLMConfig
from .embedding import EmbeddingConfig
from .vector_store import VectorStoreConfig
from .database import DatabaseConfig
from .sources import SourceConfig
from .guardrails import GuardrailConfig
from .types import LLMProvider, EmbeddingProvider, VectorStoreProvider, DatabaseProvider, DocumentSource


class Settings(AegisBaseSettings):
    """Top-level settings composing all sub-configs.

    Env vars use double-underscore nesting:
        AEGIS_LLM__PROVIDER=openai
        AEGIS_LLM__MODEL=gpt-4o
        AEGIS_EMBEDDING__PROVIDER=cohere
        AEGIS_DATABASE__URL=postgresql+asyncpg://...
    """

    app_name: str = "AegisRAG"
    environment: str = "development"

    llm: LLMConfig = LLMConfig()
    embedding: EmbeddingConfig = EmbeddingConfig()
    vector_store: VectorStoreConfig = VectorStoreConfig()
    database: DatabaseConfig = DatabaseConfig()
    sources: SourceConfig = SourceConfig()
    guardrails: GuardrailConfig = GuardrailConfig()

    @field_validator("environment")
    @classmethod
    def _validate_env(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        if v not in allowed:
            raise ValueError(f"AEGIS_ENVIRONMENT must be one of {allowed}")
        return v


@lru_cache
def get_settings() -> Settings:
    """Singleton — call this everywhere instead of re-reading .env."""
    return Settings()   