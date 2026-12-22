"""Issue #89: Sarvam is optional, its key stays on the server, and only the assistant's own lines can be spoken."""
import io
import json
import urllib.error
from pathlib import Path

import pytest

from agents.voice import sarvam
from agents.voice.voice import RateLimiter, VoiceError
from tests.test_server import base, call  # noqa: F401  (shared server fixture)

SAID = {"messages": [{"role": "agent", "slot": "story", "text": ""}, {"role": "user", "text": "I paid 5000 rupees to a fake link"}], "lang": "en"}


@pytest.fixture(autouse=True)
def no_env_file(monkeypatch):
    monkeypatch.setattr(sarvam, "load_dotenv", lambda *a, **k: None)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.setattr(sarvam, "_cache", {})
    monkeypatch.setattr(sarvam, "LIMITER", RateLimiter(60, 60, 1500, 3600))


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-123")


class Sarvam:
    """Stands in for api.sarvam.ai."""
    def __init__(self, reply):
        self.reply, self.asked = reply, []

    def __call__(self, req, timeout=0):
        self.asked.append(req)
        if isinstance(self.reply, Exception):
            raise self.reply
        return io.BytesIO(json.dumps(self.reply).encode())


def test_without_a_key_nothing_changes(base):  # noqa: F811
    assert call(base, "GET", "/api/config")[1]["better_voice"] is False
    assert call(base, "POST", "/api/intake", SAID)[1]["say"] == {}
    assert call(base, "POST", "/api/speech/say", {"text": "hello"})[0] == 404


def test_the_key_never_reaches_the_page(base, key):  # noqa: F811
    cfg, reply = call(base, "GET", "/api/config")[1], call(base, "POST", "/api/intake", SAID)[1]
    assert cfg["better_voice"] is True and reply["say"][reply["speech"]] == sarvam.sign(reply["speech"])
    assert "test-key-123" not in json.dumps([cfg, reply])
    status, r = call(base, "POST", "/api/speech/say", {"text": "Say anything I like", "lang": "en", "sig": "x"})
    assert status == 403 and "test-key" not in json.dumps(r)


def test_hearing(key):
    api = Sarvam({"transcript": " मैंने SBI से Google Pay पर 5000 भेजे "})
    assert sarvam.hear(b"RIFFsound", "audio/webm;codecs=opus", "hi", api) == "मैंने SBI से Google Pay पर 5000 भेजे"
    req = api.asked[0]
    assert req.full_url == sarvam.STT_URL and req.get_header("Api-subscription-key") == "test-key-123"
    for part in (b"saaras:v4", b"codemix", b"hi-IN", b"RIFFsound", b'filename="answer.webm"'):
        assert part in req.data
    for audio, kind, status in ((b"", "audio/webm", 400), (b"x", "text/html", 415), (b"x" * (sarvam.MAX_AUDIO + 1), "audio/webm", 413)):
        with pytest.raises(VoiceError) as e:
            sarvam.hear(audio, kind, "en", api)
        assert e.value.status == status


def test_speaking_only_its_own_lines_and_each_once(key):
    api = Sarvam({"audios": ["QUJD"]})
    line = "Got it: 5,000 rupees."
    assert sarvam.say(line, "en", sarvam.sign(line), api) == sarvam.say(line, "en", sarvam.sign(line), api) == "QUJD"
    assert len(api.asked) == 1 and json.loads(api.asked[0].data)["model"] == "bulbul:v4-flash"
    for sig in ("", "é", sarvam.sign("another line")):
        with pytest.raises(VoiceError):
            sarvam.say(line + "!", "en", sig, api)


def test_errors_say_nothing_about_the_key(key):
    for bad in (urllib.error.HTTPError(sarvam.TTS_URL, 402, "no credit", {}, None), TimeoutError()):
        with pytest.raises(VoiceError) as e:
            sarvam.hear(b"x", "audio/webm", "en", Sarvam(bad))
        assert e.value.status == 502 and "test-key" not in e.value.message


def test_the_pages_own_lines_are_allowed():
    page = (Path(__file__).resolve().parents[1] / "web" / "app.js").read_text(encoding="utf-8")
    assert all(line in page for line in sarvam.FIXED)
