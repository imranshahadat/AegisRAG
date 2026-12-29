"""LLM provider configuration."""
from pydantic import BaseModel, SecretStr, field_validator

from .types import LLMProvider


class LLMConfig(BaseModel):
    provider: LLMProvider = LLMProvider.OPENAI
    model: str = "gpt-4o"
    api_key: SecretStr = SecretStr("")
    base_url: str | None = None
    temperature: float = 0.2
    max_tokens: int = 2048
    timeout: float = 60.0

    # Fallback chain
    fallbacks: list[LLMProvider] = []
    fallback_models: dict[str, str] = {}

    # Retry
    max_retries: int = 2
    retry_backoff: float = 1.0

    # Provider-specific keys
    gemini_api_key: SecretStr = SecretStr("")
    openrouter_api_key: SecretStr = SecretStr("")
    vercel_ai_api_key: SecretStr = SecretStr("")
    anthropic_api_key: SecretStr = SecretStr("")

    @field_validator("api_key", mode="before")
    @classmethod
    def _require_key_for_cloud(cls, v, info) -> str:
        provider = info.data.get("provider")
        if provider in (
            LLMProvider.OPENAI,
            LLMProvider.GEMINI,
            LLMProvider.VERCEL,
            LLMProvider.OPENROUTER,
            LLMProvider.ANTHROPIC,
        ) and not v:
            raise ValueError(f"LLM__API_KEY is required for {provider.value} provider")
        return v   