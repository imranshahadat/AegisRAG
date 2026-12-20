"""Pydantic settings loaded from the environment (.env)."""
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict