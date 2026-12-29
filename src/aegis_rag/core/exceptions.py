"""Domain exception hierarchy."""


class AegisError(Exception):
    """Base for every AegisRAG error — never raise bare Exception."""


# ─── Config / bootstrap ─────────────────────────────────────────
class ConfigurationError(AegisError):
    """Missing or invalid settings (bad provider, empty key, ...)."""


# ─── LLM ────────────────────────────────────────────────────────
class LLMError(AegisError):
    """A provider call failed after retries."""


class LLMRateLimitError(LLMError):
    """429 from the provider — worth retrying with backoff."""


class LLMAuthError(LLMError):
    """Bad/expired key — do NOT retry, fall back to next provider."""


class LLMTimeoutError(LLMError):
    """Provider exceeded settings.llm_timeout."""


class LLMAllProvidersFailedError(LLMError):
    """Primary + every fallback exhausted."""


# ─── Guardrails / pipeline ──────────────────────────────────────
class GuardrailViolation(AegisError):
    """Input or output guard blocked the content."""

    def __init__(self, guard: str, reason: str) -> None:
        self.guard = guard
        self.reason = reason
        super().__init__(f"[{guard}] {reason}")


class NoEvidenceError(AegisError):
    """Retrieved chunks scored below threshold — pipeline must refuse."""
