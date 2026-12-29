# tests/unit/core/test_llm_gateway.py
"""Unit tests for the LLM gateway retry/fallback policy — no SDKs needed."""
import asyncio

import pytest

from aegis_rag.core.exceptions import (
    LLMAuthError,
    LLMAllProvidersFailedError,
    LLMRateLimitError,
)
from aegis_rag.domain.interfaces.llm import ILLMProvider
from aegis_rag.infrastructure.llm.base import Completion


class FakeProvider(ILLMProvider):
    def __init__(self, name, failures=0, exc=LLMRateLimitError("429")):
        self._name = name  # noqa: shadowed by the `name` property below
        self._failures = failures
        self._exc = exc
        self.calls = 0

    @property
    def name(self) -> str:
        return self._name

    async def complete(self, prompt, *, system=None, temperature=None, max_tokens=None):
        self.calls += 1
        if self.calls <= self._failures:
            raise self._exc
        return Completion(text=f"ok:{self.name}", provider=self.name,
                          model="fake", tokens_used=1)


def make_gateway(monkeypatch, primary, fallbacks, retries=2, backoff=0.0):
    from aegis_rag.core.config import Settings
    from aegis_rag.infrastructure.llm.gateway import LLMGateway

    settings = Settings(
        llm_max_retries=retries, llm_retry_backoff=backoff, llm_api_key="x")
    gw = LLMGateway.__new__(LLMGateway)  # bypass __init__ (no SDK build)
    gw._settings = settings
    gw._primary = primary
    gw._fallbacks = list(fallbacks)
    return gw


def test_primary_success_no_fallback():
    p = FakeProvider("openai")
    gw = make_gateway(None, p, [])
    result = asyncio.run(gw.complete("hi"))
    assert result.text == "ok:openai"
    assert p.calls == 1


def test_rate_limit_retried_then_succeeds():
    p = FakeProvider("openai", failures=2)  # fails twice, succeeds on 3rd
    gw = make_gateway(None, p, [], retries=2, backoff=0.0)
    result = asyncio.run(gw.complete("hi"))
    assert result.text == "ok:openai"
    assert p.calls == 3


def test_rate_limit_exhausted_falls_back():
    p = FakeProvider("openai", failures=99)
    fb = FakeProvider("gemini")
    gw = make_gateway(None, p, [fb], retries=1, backoff=0.0)
    result = asyncio.run(gw.complete("hi"))
    assert result.text == "ok:gemini"
    assert p.calls == 2   # primary + 1 retry
    assert fb.calls == 1


def test_auth_error_not_retried():
    p = FakeProvider("openai", failures=99, exc=LLMAuthError("bad key"))
    gw = make_gateway(None, p, [], retries=3, backoff=0.0)
    with pytest.raises(LLMAllProvidersFailedError):
        asyncio.run(gw.complete("hi"))
    assert p.calls == 1  # auth failure must not burn retries


def test_all_fail_raises():
    p = FakeProvider("openai", failures=99)
    fb = FakeProvider("gemini", failures=99)
    gw = make_gateway(None, p, [fb], retries=0, backoff=0.0)
    with pytest.raises(LLMAllProvidersFailedError):
        asyncio.run(gw.complete("hi"))
