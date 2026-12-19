"""The Claude wrapper, with a fake anthropic client (no real API calls)."""

from types import SimpleNamespace

import anthropic
import pytest

from agents import llm


def fake_client(reply=None, stop_reason="end_turn", error=None, seen=None):
    def create(**kwargs):
        if seen is not None:
            seen.update(kwargs)
        if error:
            raise error
        blocks = [SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=reply or "")]
        return SimpleNamespace(stop_reason=stop_reason, content=blocks)
    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))


def test_returns_text_and_uses_model_from_env(monkeypatch):
    monkeypatch.setenv("GHA_MODEL", "claude-sonnet-5-5")
    seen = {}
    out = llm.complete("sys", [{"role": "user", "content": "hi"}], client=fake_client("hello", seen=seen))
    assert out == "hello"
    assert seen["model"] == "claude-sonnet-5-5" and seen["system"] == "sys" and seen["fallbacks"] == "default"


def test_refusal_and_api_errors_raise_llm_error():
    with pytest.raises(llm.LLMError):
        llm.complete("s", [], client=fake_client("", stop_reason="refusal"))
    with pytest.raises(llm.LLMError):
        llm.complete("s", [], client=fake_client(error=anthropic.AnthropicError("no key")))


def test_off_unless_flag_set(monkeypatch):
    monkeypatch.setattr(llm.voice, "load_dotenv", lambda *a, **k: None)
    monkeypatch.delenv("GHA_USE_AI", raising=False)
    assert llm.enabled() is False
    monkeypatch.setenv("GHA_USE_AI", "1")
    assert llm.enabled() is True
