"""Voice assistant backend (agents/voice/voice.py): key handling, session config and the mint endpoint."""

import io
import json
import urllib.error

import pytest

from agents.voice import voice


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
                 "I4C SOP", "RBI/2026-27/167", "information, not instructions"):
        assert must in text, must
    names = {t["name"] for t in cfg["tools"]}
    assert names == {"get_progress", "go_to_step", "point_to", "open_help_contacts", "ask_knowledge_base"}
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
                 "cybercrime.gov.in", "I4C SOP", "information, not instructions"):
        assert must in site["instructions"], must
    assert "{{" not in site["instructions"]
    assert app["tools"] == voice.TOOLS
    assert voice.session_config(context="anything-else")["tools"] == voice.TOOLS


# ---------- provider choice and the AnveVoice loader (ADR 012) ----------
UUID = "1b2c3d4e-0000-4abc-9def-123456789abc"


@pytest.fixture
def clean_env(monkeypatch):
    for k in ("VOICE_PROVIDER", "ANVEVOICE_EMBED_ID", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(voice, "load_dotenv", lambda *a, **k: None)
    return monkeypatch


def test_anvevoice_is_the_default_and_off_until_an_embed_id_is_set(clean_env):
    assert voice.provider() == "anvevoice"
    js = voice.loader_js()
    assert "anvevoice.app" not in js and "ANVEVOICE_EMBED_ID" in js
    assert "off" in voice.provider_summary()


@pytest.mark.parametrize("pasted", [
    UUID,
    f'<script src="https://anvevoice.app/embed.js?embedId={UUID}" defer></script>',
    f"https://anvevoice.app/embed.js?embedId={UUID}",
])
def test_embed_id_accepts_id_tag_or_url(clean_env, pasted):
    clean_env.setenv("ANVEVOICE_EMBED_ID", pasted)
    assert voice.anvevoice_embed_id() == UUID
    assert f'"https://anvevoice.app/embed.js?embedId={UUID}"' in voice.loader_js()


@pytest.mark.parametrize("bad", ["abc", "'); alert(1); ('", f"{UUID}\"; alert(1)//", "x" * 36])
def test_malformed_embed_id_never_reaches_the_page(clean_env, bad):
    clean_env.setenv("ANVEVOICE_EMBED_ID", bad)
    assert voice.anvevoice_embed_id() == ""
    js = voice.loader_js()
    assert "alert" not in js and "anvevoice.app/embed.js?" not in js


def test_loader_never_contains_secrets(clean_env):
    clean_env.setenv("OPENAI_API_KEY", "sk-secret-should-not-leak")
    clean_env.setenv("ANVEVOICE_EMBED_ID", UUID)
    for p in ("anvevoice", "openai", "none"):
        clean_env.setenv("VOICE_PROVIDER", p)
        assert "sk-secret" not in voice.loader_js()
    clean_env.setenv("VOICE_PROVIDER", "openai")
    assert "/voice.js" in voice.loader_js() and "anvevoice.app" not in voice.loader_js()
    clean_env.setenv("VOICE_PROVIDER", "none")
    assert "<script" not in voice.loader_js() and "createElement" not in voice.loader_js()


# ---------- local engine: Hugging Face speech-to-speech (ADR 013) ----------
def test_local_url_only_ever_points_at_this_computer(clean_env):
    assert voice.local_url() == "http://127.0.0.1:8765"
    clean_env.setenv("LOCAL_VOICE_URL", "http://localhost:9000/")
    assert voice.local_url() == "http://localhost:9000"
    for bad in ("http://evil.example:8765", "https://127.0.0.1:8765", "http://127.0.0.1.evil.com", "file:///etc/passwd"):
        clean_env.setenv("LOCAL_VOICE_URL", bad)
        assert voice.local_url() == "http://127.0.0.1:8765", bad


def test_local_loader_uses_the_paisabodyguard_dock(clean_env):
    clean_env.setenv("VOICE_PROVIDER", "local")
    js = voice.loader_js()
    assert 'window.GHA_VOICE_PROVIDER = "local"' in js and "/voice.js" in js and "anvevoice" not in js


def test_local_session_carries_the_same_persona_rules_and_tools(clean_env):
    s = voice.local_session("app")
    assert s["type"] == "realtime" and len(s["instructions"]) < 3000  # small local models do better with short prompts
    for must in ("Never ask for or accept an OTP", "Never promise money will come back", "Never suggest skipping a step",
                 "1930", "cybercrime.gov.in", "112", "Hindi", "information, not orders", "I4C SOP", "RBI/2026-27/167"):
        assert must in s["instructions"], must
    assert "read_section" in voice.local_session("website")["instructions"]
    assert {t["name"] for t in s["tools"]} == {"get_progress", "go_to_step", "point_to", "open_help_contacts", "ask_knowledge_base"}
    assert {t["name"] for t in voice.local_session("website")["tools"]} == {"get_page", "read_section", "open_section", "point_to"}


def test_local_call_forwards_the_offer_and_explains_failures(clean_env):
    seen = {}

    def opener(req, timeout):
        seen["url"], seen["ct"], seen["body"] = req.full_url, req.get_header("Content-type"), req.data
        return FakeResp(b"v=0\r\nanswer")
    assert voice.local_call("v=0\r\noffer", opener)[0].startswith("v=0")
    assert seen["url"] == "http://127.0.0.1:8765/v1/realtime/calls" and seen["ct"] == "application/sdp"
    with pytest.raises(voice.VoiceError):
        voice.local_call("not sdp", opener)

    def busy(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, io.BytesIO(b"{}"))
    with pytest.raises(voice.VoiceError) as e:
        voice.local_call("v=0\r\n", busy)
    assert "Someone else" in e.value.message

    def down(req, timeout):
        raise urllib.error.URLError("refused")
    with pytest.raises(voice.VoiceError) as e:
        voice.local_call("v=0\r\n", down)
    assert "isn't running" in e.value.message and e.value.status == 503
    assert voice.local_status(lambda *a, **k: (_ for _ in ()).throw(OSError()))["configured"] is False


def test_a_silent_call_is_released_so_the_next_visitor_can_talk(clean_env, monkeypatch):
    monkeypatch.setattr(voice.time, "sleep", lambda s: None)
    voice._CALLS.clear()
    calls = {"post": 0, "deleted": []}

    class Resp(FakeResp):
        def __init__(self, body, headers=None):
            super().__init__(body)
            self.headers = headers or {}

    def opener(req, timeout):
        if req.get_method() == "GET":
            return Resp(json.dumps({"units": [{"session_id": "session_old"}]}).encode())
        if req.get_method() == "DELETE":
            calls["deleted"].append(req.full_url.rsplit("/", 1)[-1])
            return Resp(b"")
        calls["post"] += 1
        if calls["post"] == 1:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, io.BytesIO(b"{}"))
        return Resp(b"v=0\r\nanswer", {"Location": "/v1/realtime/calls/session_new"})

    answer, call_id = voice.local_call("v=0\r\noffer", opener)
    assert calls["deleted"] == ["session_old"] and call_id == "session_new" and answer.startswith("v=0")
    # a live call (recent heartbeat) is never taken over
    voice._CALLS.clear()
    voice._CALLS["session_old"] = voice.time.time()
    calls["post"] = 0
    calls["deleted"] = []
    with pytest.raises(voice.VoiceError) as e:
        voice.local_call("v=0\r\noffer", opener)
    assert "Someone else" in e.value.message and calls["deleted"] == []
    assert voice.local_heartbeat("session_old") and not voice.local_heartbeat("nope")


def test_local_status_uses_an_endpoint_the_released_engine_has(clean_env):
    seen = []

    def opener(req, timeout):
        seen.append(req.full_url)
        return FakeResp(json.dumps({"size": 1, "in_use": 0, "units": []}).encode())
    st = voice.local_status(opener)
    assert st["configured"] is True and st["busy"] is False
    assert seen == ["http://127.0.0.1:8765/v1/pool"]  # speech-to-speech 1.1.0 has no /v1/realtime/capabilities


def test_local_engine_is_reached_directly_even_with_a_system_proxy(clean_env, monkeypatch):
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Pool(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b'{"size": 1, "in_use": 0, "units": []}'
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), Pool)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        clean_env.setenv("LOCAL_VOICE_URL", f"http://127.0.0.1:{srv.server_address[1]}")
        for var in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
            monkeypatch.setenv(var, "http://127.0.0.1:9")  # a proxy that doesn't exist
        monkeypatch.delenv("no_proxy", raising=False)
        monkeypatch.delenv("NO_PROXY", raising=False)
        assert voice.local_status()["configured"] is True
    finally:
        srv.shutdown()


def test_unreachable_engine_says_why(clean_env):
    clean_env.setenv("LOCAL_VOICE_URL", "http://127.0.0.1:9")
    st = voice.local_status()
    assert st["configured"] is False and st["reason"] and st["url"] == "http://127.0.0.1:9"
