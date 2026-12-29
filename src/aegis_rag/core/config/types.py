"""Enums for Aegis RAG configuration."""
from enum import Enum


class LLMProvider(str, Enum):
    OPENAI = "openai"
    GEMINI = "gemini"
    VERCEL = "vercel"
    OPENROUTER = "openrouter"
    ANTHROPIC = "anthropic"


class EmbeddingProvider(str, Enum):
    COHERE = "cohere"
    OPENAI = "openai"
    SUDO_ABC = "sudo_abc"


class VectorStoreProvider(str, Enum):
    QDRANT = "qdrant"
    PINECONE = "pinecone"


class DatabaseProvider(str, Enum):
    POSTGRESQL = "postgresql"


class DocumentSource(str, Enum):
    GOOGLE_DRIVE = "googledrive"
    S3 = "s3"
    SHAREPOINT = "sharepoint"
    LOCAL_FS = "local_fs"
    WEB_CRAWL = "web_crawl"   