"""Sarvam AI as an optional better voice for the Step 1 conversation (issue #89, ADR 022).

On only when SARVAM_API_KEY is set; otherwise the browser's own free speech is used. The key stays on this server:
the browser sends a recording and gets text back (Saaras v4, codemix: "SBI" and "Google Pay" stay in Latin script), or
sends one of the assistant's own lines and gets sound back (Bulbul v4 Flash). What was heard takes the same path as
typing, so it is only ever data. Standard library only.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import urllib.error
import urllib.request

from agents.voice.voice import RateLimiter, VoiceError, load_dotenv

STT_URL = "https://api.sarvam.ai/speech-to-text"
TTS_URL = "https://api.sarvam.ai/text-to-speech"
LANG = {"en": "en-IN", "hi": "hi-IN"}
MAX_AUDIO = 3 * 1024 * 1024  # an answer is under 30 seconds (the limit of Sarvam's quick API)
AUDIO = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "mp4", "audio/wav": "wav"}
KEYTERMS = ["SBI", "HDFC", "ICICI", "Axis Bank", "Kotak", "PNB", "Google Pay", "PhonePe", "Paytm", "BHIM", "UPI", "UTR", "KYC", "lakh", "crore"]
# Lines the page says by itself (web/app.js); everything else must come signed from /api/intake.
FIXED = {
    "Sorry, I didn't catch that. Please say it again, or type it.", "माफ़ कीजिए, मैं सुन नहीं पाई। कृपया फिर से बोलिए, या लिख दीजिए।",
    "What would you like to add or change? Type or say it, then tap “Review my details”.",
    "आप क्या जोड़ना या बदलना चाहते हैं? लिखें या बोलें, फिर “मेरी जानकारी देखें” दबाएँ।",
}
LIMITER = RateLimiter(per_client=60, per_client_window=60, total=1500, total_window=3600)
_cache: dict[tuple[str, str], str] = {}
_lock = threading.Lock()


def _key() -> str:
    load_dotenv()
    return os.environ.get("SARVAM_API_KEY", "").strip()


def enabled() -> bool:
    return bool(_key())


def sign(text: str) -> str:
    """Marks a line as the assistant's own, so nobody can spend the project's credit on other text."""
    return hmac.new(hashlib.sha256(b"gha-say:" + _key().encode()).digest(), text.encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def signatures(reply: dict) -> dict[str, str]:
    """{line: signature} for every line the page may say from one reply of the conversation."""
    if not enabled():
        return {}
    return {reply[k]: sign(reply[k]) for k in ("speech", "readback", "speech_rest") if reply.get(k)}


def _send(req: urllib.request.Request, opener) -> dict:
    try:
        with opener(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):  # refused, out of credit, slow, or not JSON: the page goes back to the browser's speech
        raise VoiceError(502, "The voice service isn't answering.") from None


def hear(audio: bytes, content_type: str, lang: str, opener=urllib.request.urlopen) -> str:
    """One recorded answer to text."""
    kind = (content_type or "").split(";", 1)[0].strip().lower()
    if not enabled():
        raise VoiceError(404, "Not found.")
    if kind not in AUDIO:
        raise VoiceError(415, "That kind of audio isn't supported.")
    if not 0 < len(audio) <= MAX_AUDIO:
        raise VoiceError(413 if audio else 400, "That recording can't be used.")
    boundary = "----GoldenHour" + secrets.token_hex(12)
    fields = {"model": "saaras:v4", "mode": "codemix", "language_code": LANG.get(lang, "en-IN"), "keyterms": json.dumps(KEYTERMS)}
    body = b"".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="answer.{AUDIO[kind]}"\r\n'
             f"Content-Type: {kind}\r\n\r\n").encode() + audio + f"\r\n--{boundary}--\r\n".encode()
    data = _send(urllib.request.Request(STT_URL, data=body, method="POST", headers={
        "api-subscription-key": _key(), "Content-Type": f"multipart/form-data; boundary={boundary}"}), opener)
    return str(data.get("transcript") or "").strip()[:1000]


def say(text: str, lang: str, sig: str, opener=urllib.request.urlopen) -> str:
    """One of the assistant's own lines to an MP3 (base64). Kept in memory, so a repeated line is paid for once."""
    if not enabled():
        raise VoiceError(404, "Not found.")
    if not text or len(text) > 2000 or not (text in FIXED or hmac.compare_digest(sign(text).encode(), str(sig).encode("utf-8", "replace"))):
        raise VoiceError(403, "Only the assistant's own lines can be spoken.")
    lang = lang if lang in LANG else "en"
    with _lock:
        if (text, lang) in _cache:
            return _cache[(text, lang)]
    data = _send(urllib.request.Request(TTS_URL, data=json.dumps({
        "text": text, "language_code": LANG[lang], "model": "bulbul:v4-flash", "output_audio_codec": "mp3",
        "speaker": os.environ.get("SARVAM_SPEAKER", "").strip() or "simran_enhi_customer"}).encode("utf-8"), method="POST",
        headers={"api-subscription-key": _key(), "Content-Type": "application/json"}), opener)
    audio = next(iter(data.get("audios") or []), "")
    if not isinstance(audio, str) or not audio:
        raise VoiceError(502, "The voice service isn't answering.")
    with _lock:
        if len(_cache) >= 300:
            _cache.pop(next(iter(_cache)))
        _cache[(text, lang)] = audio
    return audio
