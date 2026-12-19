"""Pydantic settings loaded from the environment (.env)."""
from pydantic_settings import BaseSettings,settings


class Settings(BaseSettings):
    app_env: str = "dev"
    ai_gateway_api_key: str = ""
    # Vercel AI Gateway is OpenAI-compatible
    llm_base_url: str = "https://ai-gateway.vercel.sh/v1"
    llm_model: str = "openai/gpt-4o-mini"

    class Config:
        env_file = ".env"


settings = Settings()