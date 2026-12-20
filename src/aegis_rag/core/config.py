"""Pydantic settings loaded from the environment (.env)."""
# src/aegis_rag/core/config.py
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


# ─── Reusable model endpoint ────────────────────────────────────────────────

class ModelEndpoint(BaseModel):
    """A single LLM/embedding endpoint (OpenAI-compatible)."""
    model: str
    base_url: str = "https://ai-gateway.vercel.sh/v1"
    api_key: SecretStr = SecretStr("")
    # Multimodal capabilities (extend as needed)
    modalities: list[str] = Field(default_factory=lambda: ["text"])


# ─── LLM config: primary + fallback chain ───────────────────────────────────

class LLMConfig(BaseModel):
    primary: ModelEndpoint = Field(
        default_factory=lambda: ModelEndpoint(model="openai/gpt-4o-mini")
    )
    fallbacks: list[ModelEndpoint] = Field(default_factory=list)

    @property
    def all_models(self) -> list[ModelEndpoint]:
        """Ordered chain: primary first, then fallbacks."""
        return [self.primary, *self.fallbacks]


# ─── Embedding config: primary + fallback ───────────────────────────────────

class EmbeddingConfig(BaseModel):
    primary: ModelEndpoint = Field(
        default_factory=lambda: ModelEndpoint(model="openai/text-embedding-3-small")
    )
    fallbacks: list[ModelEndpoint] = Field(default_factory=list)
    dimensions: int = 1536

    @property
    def all_models(self) -> list[ModelEndpoint]:
        return [self.primary, *self.fallbacks]


# ─── Root settings ──────────────────────────────────────────────────────────

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="AEGIS_",
        env_nested_delimiter="__",
        extra="ignore",
        frozen=True,
    )

    app_env: str = "dev"
    debug: bool = False

    # LLM (primary + fallbacks)
    llm: LLMConfig = Field(default_factory=LLMConfig)

    # Embeddings (primary + fallbacks)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)

    # Vector store
    vector_store_url: str = "http://localhost:6333"
    vector_store_collection: str = "aegis_docs"

    # Chunking
    chunk_size: int = 512
    chunk_overlap: int = 64

    # Database
    database_url: str = "sqlite+aiosqlite:///./aegis.db"

    # Rate limiting
    rate_limit_per_minute: int = 60


settings = Settings()   