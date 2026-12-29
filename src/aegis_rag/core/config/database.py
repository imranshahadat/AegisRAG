"""Database & cache configuration."""
from pydantic import BaseModel, SecretStr

from .types import DatabaseProvider


class DatabaseConfig(BaseModel):
    provider: DatabaseProvider = DatabaseProvider.POSTGRESQL
    url: SecretStr = SecretStr("postgresql+asyncpg://localhost/aegis")
    pool_size: int = 10
    max_overflow: int = 20

    redis_url: SecretStr = SecretStr("redis://localhost:6379/0")   