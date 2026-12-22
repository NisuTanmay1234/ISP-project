"""Client for the language model that powers the Triage, Drafter and Checker agents.

Two providers, one interface (ADR 023):
- Google Gemini, only when GEMINI_API_KEY is set (the deployed site on Vercel). The key lives in the host's
  environment settings, never in code. Case text sent to it has OTPs/PINs hidden first (intake.redact).
- Otherwise the free local model below.

The model runs on this computer: `mlx_lm.server` (MIT) with Qwen3 (Apache-2.0), started by
scripts/local_voice/run.sh next to the voice engine. It speaks the OpenAI-compatible Chat Completions
API, so this module only needs urllib. No account, no key, no cost. If it isn't running, every agent
falls back to the code stand-ins in agents/shared/demo.py, which are tested and always safe.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request

from agents.voice.voice import load_dotenv

DEFAULT_URL = "http://127.0.0.1:8766/v1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"  # Gemini's OpenAI-compatible API
GEMINI_DEFAULT_MODEL = "gemini-2.5-flash-lite"  # free tier, fast; override with GEMINI_MODEL
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via a system proxy
_cache: dict = {"at": 0.0, "model": None}


class LLMUnavailable(Exception):
    pass


def base_url() -> str:
    load_dotenv()
    url = os.environ.get("LOCAL_LLM_URL", DEFAULT_URL).strip().rstrip("/") or DEFAULT_URL
    # Only a model on this computer: case details never go to another machine by mistake.
    if not re.match(r"^http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?(/v1)?$", url):
        return DEFAULT_URL
    return url if url.endswith("/v1") else url + "/v1"


def gemini_key() -> str | None:
    load_dotenv()
    return os.environ.get("GEMINI_API_KEY", "").strip() or None


def provider() -> str | None:
    """"gemini", "local" or None (no model: the agents use their code stand-ins)."""
    if gemini_key():
        return "gemini"
    return "local" if model_name() else None


def model_name(opener=_DIRECT.open) -> str | None:
    """The model in use, or None if there is none. The local check is cached for 20 s."""
    if gemini_key():
        return os.environ.get("GEMINI_MODEL", "").strip() or GEMINI_DEFAULT_MODEL
    if time.time() - _cache["at"] < 20:
        return _cache["model"]
    model = None
    try:
        with opener(urllib.request.Request(base_url() + "/models"), timeout=2) as r:
            data = json.loads(r.read().decode("utf-8"))
        if not isinstance(data.get("data"), list):
            raise ValueError("not an OpenAI-compatible server")
        # mlx_lm.server lists every model in the download cache; "default_model" means the one it loaded.
        model = os.environ.get("LOCAL_LLM_MODEL") or "default_model"
    except Exception:  # noqa: BLE001 - not running
        model = None
    _cache.update(at=time.time(), model=model)
    return model


def available() -> bool:
    return model_name() is not None


def _gemini_chat(system: str, user: str, *, max_tokens: int, temperature: float, timeout: float, opener) -> str:
    body = {"model": model_name(), "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens, "temperature": temperature}
    req = urllib.request.Request(GEMINI_URL + "/chat/completions", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + gemini_key()})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=min(timeout, 25)) as r:
            data = json.loads(r.read().decode("utf-8"))
        text = data["choices"][0]["message"].get("content") or ""
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as e:
        # includes the free tier's daily limit (HTTP 429): the agents fall back to their code stand-ins
        raise LLMUnavailable(f"Gemini didn't answer: {type(e).__name__}")
    if not text.strip():
        raise LLMUnavailable("Gemini sent an empty reply.")
    return text.strip()


def chat(system: str, user: str, *, max_tokens: int = 600, temperature: float = 0.2, timeout: float = 90,
         opener=None) -> str:
    if gemini_key():
        return _gemini_chat(system, user, max_tokens=max_tokens, temperature=temperature, timeout=timeout, opener=opener)
    opener = opener or _DIRECT.open
    model = model_name(opener)
    if model is None:
        raise LLMUnavailable("No local model is running.")
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system},
                     # "/no_think" switches off Qwen3's slow reasoning mode; other models ignore it.
                     {"role": "user", "content": user + "\n/no_think"}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(base_url() + "/chat/completions", data=json.dumps(body).encode("utf-8"),
                                 method="POST", headers={"Content-Type": "application/json"})
    try:
        with opener(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        _cache.update(at=0.0)
        raise LLMUnavailable(f"The local model didn't answer: {e}")
    text = data["choices"][0]["message"].get("content") or ""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


_ANGLES = str.maketrans({"<": "‹", ">": "›", "＜": "‹", "＞": "›"})


def defang(text: str) -> str:
    """Angle brackets become ‹ ›, so untrusted text can't write the <<< >>> data-block markers."""
    return (text or "").translate(_ANGLES)


def data_block(text: str, limit: int = 1500, empty: str = "(none)") -> str:
    """Untrusted text (story, SMS, OCR, typed or spoken answers) between <<< and >>> for a prompt.

    Angle brackets inside the text become ‹ ›, so the text can never close the block early with ">>>"
    (or open a fake one with "<<<") and have the rest read as instructions."""
    body = defang((text or "").strip()[:limit]) or empty
    return "<<<\n" + body + "\n>>>"


def json_reply(system: str, user: str, **kw) -> dict:
    """Ask for JSON and parse the first object in the reply. Raises ValueError if there isn't one."""
    text = chat(system, user, **kw)
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("The model didn't reply with JSON.")
    return json.loads(m.group(0))
