"""Pydantic settings loaded from the environment (.env)."""
# src/aegis_rag/core/config.py
from enum import Enum
from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# SecretStr will priint *** if any api key leaks in the terminal
# type safe so i cannot chnage the values or enter the duplicated values
class LLMProvider(str, Enum):

    GEMINI = "gemini"
    VERCEL = "vercel"
    OPENROUTER = "openrouter"

class EMBEDProvider(str,Enum):
     COHERE = "cohere"
     "SudoABC" = "sudo_abc"

class VectorStore(str,Enum):
     QDRRANT = "qdrant" 


class DataBase(str,Enum):
     POSTGRESQL = "postgresql" 

    # ___where the document comes from or the source of documents 
    #  
class SOurcesforDocument(str,Enum):
     GOOGLEDRIVE = "googledrive"
     S3 = "S3"
     Sharepoint="sharepoint" 
    #  hi ai add two more source providers
# this will read the env file and prefrences the env file only 
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="AEGIS_",
        case_sensitive=False,
    )


    app_name: str = "AegisRAG"
    environment: str = "development"


    llm_provider:LLMProvider = LLMProvider.OPENAI
    llm_model: str = "gpt-4o"
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str | None = None
    llm_temperature: float = 0.2
    llm_max_tokens: int = 2048
    llm_timeout: float = 60.0

    llm_fallbacks: list[LLMProvider] = []

    # Per-fallback model overrides (optional)
    # .env: LLM_FALLBACK_MODELS={"gemini":"gemini-2.0-flash","openrouter":"meta-llama/llama-3.1-70b"}
    llm_fallback_models: dict[str, str] = {}

    # ─── Retry ─────────────────────────────────────────────
    llm_max_retries: int = 2          # retries per provider before falling back
    llm_retry_backoff: float = 1.0   # base delay (seconds), doubles each attempt



    
    # ─── Provider-specific keys ────────────────────────────
    gemini_api_key: SecretStr = SecretStr("")
    openrouter_api_key: SecretStr = SecretStr("")
    vercel_ai_api_key: SecretStr = SecretStr("")

    # ____EMbed Provider ___________________________

    embed_provider:EMBEDProvider=EMBEDProvider.COHERE
    embedding_model: str = "text-embedding-3-small"

    pinecone_api_key: SecretStr = SecretStr("")
    pinecone_index: str = "aegis-rag"

    database_url: SecretStr = SecretStr("postgresql+asyncpg://localhost/aegis")

    redis_url: SecretStr = SecretStr("redis://localhost:6379/0")

    # ─── S3 ────────────────────────────────────────────────
    s3_bucket: str = "aegis-documents"
    aws_region: str = "us-east-1"
    aws_access_key_id: SecretStr = SecretStr("")
    aws_secret_access_key: SecretStr = SecretStr("")

    # ─── Guardrails ────────────────────────────────────────
    guardrail_enabled: bool = True
    guardrail_max_input_tokens: int = 4096

    @field_validator("llm_api_key", mode="before")
    @classmethod
    def _require_key_for_cloud(cls, v, info) -> str:
            provider = info.data.get("llm_provider")
            if provider in (LLMProvider.OPENAI, LLMProvider.GEMINI,
                            LLMProvider.VERCEL, LLMProvider.OPENROUTER,
                            LLMProvider.ANTHROPIC) and not v:
                raise ValueError(
                    f"LLM_API_KEY is required for {provider.value} provider"
                )
            return v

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