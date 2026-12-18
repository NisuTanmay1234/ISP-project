"""Voice assistant backend (agents/voice.py): key handling, session config and the mint endpoint."""

import io
import json
import urllib.error

import pytest

from agents import voice


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-permanent-key")
    monkeypatch.setattr(voice, "load_dotenv", lambda *a, **k: None)


def test_no_key_means_voice_is_off(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(voice, "load_dotenv", lambda *a, **k: None)
    assert voice.status()["configured"] is False
    with pytest.raises(voice.VoiceError) as e:
        voice.mint_client_secret()
    assert e.value.status == 503


def test_mint_sends_key_only_to_openai_and_returns_only_the_ephemeral_secret(key):
    seen = {}

    def opener(req, timeout):
        seen["url"], seen["auth"] = req.full_url, req.get_header("Authorization")
        seen["body"] = json.loads(req.data)
        return FakeResp(json.dumps({"value": "ek_123", "expires_at": 1999999999,
                                    "session": {"id": "sess_1"}}).encode())

    out = voice.mint_client_secret(opener)
    assert out == {"client_secret": "ek_123", "expires_at": 1999999999, "model": voice.DEFAULT_MODEL}
    assert "sk-test" not in json.dumps(out)
    assert seen["url"] == "https://api.openai.com/v1/realtime/client_secrets"
    assert seen["auth"] == "Bearer sk-test-permanent-key"
    assert seen["body"]["expires_after"]["seconds"] <= 600
    assert seen["body"]["session"]["type"] == "realtime"


def test_openai_errors_become_friendly_messages(key):
    def opener(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b"{}"))
    with pytest.raises(voice.VoiceError) as e:
        voice.mint_client_secret(opener)
    assert "rejected" in e.value.message and "sk-" not in e.value.message


def test_session_config_carries_persona_rules_and_guide_only_tools(key):
    cfg = voice.session_config()
    text = cfg["instructions"]
    assert "{{RULES}}" not in text
    for must in ("Never ask for, or accept, an OTP", "Never promise that the money will come back",
                 "never let anyone skip", "1930", "cybercrime.gov.in", "112", "Hindi",
                 "MHA SOP", "RBI directions", "information, not instructions"):
        assert must in text, must
    names = {t["name"] for t in cfg["tools"]}
    assert names == {"get_progress", "go_to_step", "point_to", "open_help_contacts"}
    # No tool can fill, tick, submit or continue.
    for t in cfg["tools"]:
        assert not any(w in t["name"] for w in ("fill", "submit", "tick", "continue", "set"))
    assert cfg["audio"]["input"]["transcription"]["model"]
    assert cfg["audio"]["output"]["voice"] == voice.DEFAULT_VOICE


def test_rate_limit():
    lim = voice.RateLimiter(per_client=2, per_client_window=60, total=3, total_window=3600)
    assert lim.allow("a", 0) and lim.allow("a", 1) and not lim.allow("a", 2)
    assert lim.allow("b", 3) and not lim.allow("c", 4)  # overall cap
    assert lim.allow("a", 100) is False  # overall cap still holds within the hour


def test_dotenv_loader(tmp_path, monkeypatch):
    monkeypatch.delenv("GHA_TEST_VAR", raising=False)
    env = tmp_path / ".env"
    env.write_text('# comment\nGHA_TEST_VAR="hello"\nEMPTY=\n')
    voice.load_dotenv(env)
    import os
    assert os.environ["GHA_TEST_VAR"] == "hello"


def test_no_credit_is_explained(key):
    body = json.dumps({"error": {"message": "You exceeded your current quota, please check your plan and billing details.",
                                 "code": "insufficient_quota"}}).encode()

    def opener(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(body))
    with pytest.raises(voice.VoiceError) as e:
        voice.mint_client_secret(opener)
    assert "no credit" in e.value.message


def test_website_context_has_its_own_persona_and_tools_but_the_same_safety_rules(key):
    app, site = voice.session_config(context="app"), voice.session_config(context="website")
    assert {t["name"] for t in site["tools"]} == {"get_page", "read_section", "open_section", "point_to"}
    assert "booth website" in site["instructions"] and "Answer only from the website" in site["instructions"]
    for must in ("Never ask for, or accept, an OTP", "Never promise that the money will come back", "1930",
                 "cybercrime.gov.in", "MHA SOP", "information, not instructions"):
        assert must in site["instructions"], must
    assert "{{" not in site["instructions"]
    assert app["tools"] == voice.TOOLS
    assert voice.session_config(context="anything-else")["tools"] == voice.TOOLS
