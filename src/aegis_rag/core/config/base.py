"""Base settings with shared model_config."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class AegisBaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="AEGIS_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )   