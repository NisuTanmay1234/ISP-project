"""Client for the language model that powers the Triage, Drafter and Checker agents.

Two providers, one interface (ADR 023):
- Google Gemini, only when a key is set (the deployed site on Vercel). Each agent has its own key
  (GEMINI_API_KEY_INTAKE, _TRIAGE, _DRAFTER, _CHECKER, _RAG, _EMBED; ADR 025), falling back to the shared
  GEMINI_API_KEY. Keys live in the host's environment settings, never in code, and are never logged or sent to
  the browser. Case text sent to Gemini has OTPs/PINs hidden first (intake.redact).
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


# The AI-using agents. Each reads GEMINI_API_KEY_<NAME> (and GEMINI_MODEL_<NAME>), else the shared one (ADR 025).
AGENTS = ("intake", "triage", "drafter", "checker", "rag", "embed")
# Other spellings an agent's own key is also read from (the live site has GEMINI_API_KEY_EMBEB; owner's choice).
ALIASES = {"embed": ("EMBEB",)}


def _own(base: str, agent: str) -> str:
    for name in (agent.upper(),) + ALIASES.get(agent, ()):
        value = os.environ.get(f"{base}_{name}", "").strip()
        if value:
            return value
    return ""


def _agent_env(base: str, agent: str | None) -> str:
    """GEMINI_API_KEY_DRAFTER for agent "drafter" if it is set, else GEMINI_API_KEY."""
    load_dotenv()
    if agent:
        if agent not in AGENTS:
            raise ValueError(f"Unknown agent: {agent}")
        own = _own(base, agent)
        if own:
            return own
    return os.environ.get(base, "").strip()


def gemini_key(agent: str | None = None) -> str | None:
    """The Gemini key this agent uses: its own, else the shared GEMINI_API_KEY, else None. Never log it."""
    return _agent_env("GEMINI_API_KEY", agent) or None


def key_source(agent: str) -> str | None:
    """"own", "shared" or None: which key an agent uses, for /api/config (never the key itself)."""
    load_dotenv()
    if _own("GEMINI_API_KEY", agent):
        return "own"
    return "shared" if os.environ.get("GEMINI_API_KEY", "").strip() else None


def provider(agent: str | None = None) -> str | None:
    """"gemini", "local" or None (no model: the agents use their code stand-ins).

    Without an agent: "gemini" if any agent has a key (what the site as a whole uses)."""
    if gemini_key(agent) or (agent is None and any(gemini_key(a) for a in AGENTS)):
        return "gemini"
    return "local" if model_name() else None


def checker_shares_drafter_key() -> bool:
    """True when the Checker and the Drafter would use the same Gemini key (ADR 025 asks for separate ones)."""
    d, c = gemini_key("drafter"), gemini_key("checker")
    return bool(d) and d == c


def model_name(opener=_DIRECT.open, agent: str | None = None) -> str | None:
    """The model this agent uses, or None if there is none. The local check is cached for 20 s."""
    if gemini_key(agent):
        return _agent_env("GEMINI_MODEL", agent) or GEMINI_DEFAULT_MODEL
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


def available(agent: str | None = None) -> bool:
    return model_name(agent=agent) is not None


def _gemini_chat(system: str, user: str, *, max_tokens: int, temperature: float, timeout: float, opener,
                 agent: str | None) -> str:
    body = {"model": model_name(agent=agent), "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens, "temperature": temperature}
    req = urllib.request.Request(GEMINI_URL + "/chat/completions", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + gemini_key(agent)})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=min(timeout, 25)) as r:
            data = json.loads(r.read().decode("utf-8"))
        text = data["choices"][0]["message"].get("content") or ""
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as e:
        # includes the free tier's daily limit (HTTP 429): the agents fall back to their code stand-ins
        raise LLMUnavailable(f"Gemini didn't answer: {type(e).__name__} {getattr(e, 'code', '')}".strip())
    if not text.strip():
        raise LLMUnavailable("Gemini sent an empty reply.")
    return text.strip()


def chat(system: str, user: str, *, max_tokens: int = 600, temperature: float = 0.2, timeout: float = 90,
         opener=None, agent: str | None = None) -> str:
    """One model call for one agent: its own Gemini key, else the shared one, else the local model."""
    if gemini_key(agent):
        return _gemini_chat(system, user, max_tokens=max_tokens, temperature=temperature, timeout=timeout,
                            opener=opener, agent=agent)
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
