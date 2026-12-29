"""Embedding provider configuration."""
from pydantic import BaseModel, SecretStr

from .types import EmbeddingProvider


class EmbeddingConfig(BaseModel):
    provider: EmbeddingProvider = EmbeddingProvider.COHERE
    model: str = "text-embedding-3-small"
    api_key: SecretStr = SecretStr("")   