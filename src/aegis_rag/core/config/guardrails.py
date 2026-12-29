"""Guardrail / safety configuration."""
from pydantic import BaseModel


class GuardrailConfig(BaseModel):
    enabled: bool = True
    max_input_tokens: int = 4096
    max_output_tokens: int = 4096
    blocked_topics: list[str] = []   