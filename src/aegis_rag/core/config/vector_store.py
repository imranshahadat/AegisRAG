"""Vector store configuration."""
from pydantic import BaseModel, SecretStr

from .types import VectorStoreProvider


class VectorStoreConfig(BaseModel):
    provider: VectorStoreProvider = VectorStoreProvider.QDRANT

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: SecretStr = SecretStr("")
    qdrant_collection: str = "aegis"

    # Pinecone
    pinecone_api_key: SecretStr = SecretStr("")
    pinecone_index: str = "aegis-rag"
    pinecone_environment: str = "us-west-0"   