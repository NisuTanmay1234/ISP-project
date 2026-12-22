"""Gemini as the cloud model when GEMINI_API_KEY is set (ADR 023); the local model otherwise."""
import io
import json
import urllib.error

import pytest

from agents.shared import llm


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)


def test_without_a_key_the_local_model_is_used(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm.gemini_key() is None
    assert llm.provider() in ("local", None)


def test_with_a_key_gemini_answers_through_its_openai_compatible_api(key):
    seen = {}

    def opener(req, timeout):
        seen["url"], seen["auth"], seen["timeout"] = req.full_url, req.headers.get("Authorization"), timeout
        seen["body"] = json.loads(req.data)
        return FakeResponse(json.dumps({"choices": [{"message": {"content": " Drafted. "}}]}).encode())

    assert llm.provider() == "gemini" and llm.available()
    assert llm.chat("system rules", "case text", opener=opener) == "Drafted."
    assert seen["url"] == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    assert seen["auth"] == "Bearer test-key-not-real"
    assert seen["body"]["model"] == llm.GEMINI_DEFAULT_MODEL
    assert seen["body"]["messages"][0] == {"role": "system", "content": "system rules"}
    assert "/no_think" not in seen["body"]["messages"][1]["content"]  # that switch is for the local model only
    assert seen["timeout"] <= 25  # fits a serverless request


def test_the_model_can_be_changed_without_code(key, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-something-newer")
    assert llm.model_name() == "gemini-something-newer"


@pytest.mark.parametrize("failure", [
    urllib.error.HTTPError("u", 429, "Too Many Requests (free tier limit)", {}, None),
    urllib.error.URLError("no network"),
    TimeoutError("slow"),
])
def test_any_gemini_failure_means_the_code_stand_ins_take_over(key, failure):
    def opener(req, timeout):
        raise failure

    with pytest.raises(llm.LLMUnavailable):
        llm.chat("s", "u", opener=opener)


def test_an_empty_reply_is_not_used(key):
    opener = lambda req, timeout: FakeResponse(json.dumps({"choices": [{"message": {"content": "  "}}]}).encode())
    with pytest.raises(llm.LLMUnavailable):
        llm.chat("s", "u", opener=opener)


def test_the_key_is_not_in_the_reply_or_error(key):
    def opener(req, timeout):
        raise urllib.error.URLError("boom")

    with pytest.raises(llm.LLMUnavailable) as e:
        llm.chat("s", "u", opener=opener)
    assert "test-key-not-real" not in str(e.value)
