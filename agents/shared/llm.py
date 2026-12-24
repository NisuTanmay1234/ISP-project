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

import contextvars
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
# Google retires model names (gemini-2.5-flash-lite answered 404 on the live site in Dec 2026). When the default
# model is gone, the server asks Google which models the key may use and keeps the best match here (ADR 025).
_picked: dict[str, str] = {}
_SKIP = ("preview", "exp", "image", "tts", "audio", "live", "thinking", "vision", "learnlm", "gemma", "aqa", "native")


def pick_model(ids: list[str], kind: str = "flash-lite") -> str | None:
    """The newest stable Gemini model of this kind from Google's list (e.g. "gemini-3.1-flash-lite"), else the newest
    stable "flash", else a preview of the kind. Pure: tested without a network."""
    names = [i.split("/", 1)[-1] for i in ids if isinstance(i, str)]

    def version(n: str) -> tuple:
        m = re.match(r"gemini-(\d+)(?:\.(\d+))?", n)
        return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)

    def best(cands: list[str]) -> str | None:
        # newest version first; then the plain name ("gemini-3.1-flash-lite") before dated ones ("...-001")
        return max(cands, key=lambda n: (version(n), -len(n)), default=None)

    stable = [n for n in names if n.startswith("gemini-") and not any(w in n for w in _SKIP)]
    if kind == "embedding":
        return best([n for n in names if "embedding" in n and "exp" not in n])
    lite = [n for n in stable if n.endswith(kind) or re.search(re.escape(kind) + r"(-\d+)?$", n)]
    flash = [n for n in stable if re.search(r"-flash(-\d+)?$", n)]
    preview = [n for n in names if kind in n and "preview" in n and not any(w in n for w in _SKIP if w != "preview")]
    return best(lite) or best(flash) or best(preview)


def list_models(key: str, opener=None) -> list[str]:
    req = urllib.request.Request(GEMINI_URL + "/models", headers={"Authorization": "Bearer " + key})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=6) as r:
            data = json.loads(r.read().decode("utf-8"))
        return [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict)]
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, AttributeError):
        return []


class LLMUnavailable(Exception):
    pass


# Which agents used the AI during one request, for the X-Agents response header (Inspect → Network → Headers).
# Agent names and outcomes only: never a key, a prompt or anything the person typed.
_trace: contextvars.ContextVar = contextvars.ContextVar("agents_trace", default=None)


# Tokens Gemini reports for each call in one request, for the X-Tokens header: counts only, never text.
_tokens: contextvars.ContextVar = contextvars.ContextVar("tokens_trace", default=None)


def start_trace() -> None:
    _trace.set([])
    _tokens.set([])


def count_tokens(agent: str | None, usage) -> None:
    """Adds one call's tokens from Gemini's "usage" (prompt_tokens in, completion_tokens out)."""
    t = _tokens.get()
    if t is None or not isinstance(usage, dict):
        return
    t.append((agent or "ai", int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0)))


def tokens_header() -> str:
    """e.g. "intake=412+38; drafter=1630+410; total=2042+448" (input+output per agent, in the order they ran)."""
    per: dict[str, list[int]] = {}
    for agent, i, o in _tokens.get() or []:
        a = per.setdefault(agent, [0, 0]); a[0] += i; a[1] += o
    if not per:
        return ""
    ti, to = sum(v[0] for v in per.values()), sum(v[1] for v in per.values())
    return "; ".join([f"{a}={v[0]}+{v[1]}" for a, v in per.items()] + [f"total={ti}+{to}"])


def note(agent: str | None, outcome: str) -> None:
    """outcome: "ai", or "fallback" (the AI didn't answer or its answer wasn't used: code took over)."""
    t = _trace.get()
    if t is not None:
        t.append((agent or "ai", outcome))


def trace_header() -> str:
    """e.g. "intake=ai; rag=ai; embed=ai; drafter=ai; checker=ai", in the order the agents ran ("" if none did)."""
    seen: dict[str, str] = {}
    for agent, outcome in _trace.get() or []:
        seen[agent] = outcome  # the latest outcome counts: an AI reply that code then threw out is "fallback"
    return "; ".join(f"{a}={o}" for a, o in seen.items())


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
        return _agent_env("GEMINI_MODEL", agent) or _picked.get("chat") or GEMINI_DEFAULT_MODEL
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


# Google answers 503 when its servers are busy (11 of 50 questions in the first live test). Those errors are brief,
# so one more try after a short pause usually gets an answer. Not for a timeout (the time is already used up) or
# 429 (the quota is used up: retrying only spends more).
RETRY_CODES = (500, 502, 503, 504)
RETRY_WAIT = 0.8  # seconds


def send(req: urllib.request.Request, timeout: float, opener=None, agent: str | None = None) -> dict:
    """POST to Gemini and read the JSON reply, with one retry on a busy-server error (RETRY_CODES)."""
    for attempt in (1, 2):
        try:
            with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or attempt == 2:
                raise
            note("retried", agent or "ai")  # shown in X-Agents as "retried=rag"
            time.sleep(RETRY_WAIT)
    raise AssertionError("unreachable")


def _gemini_chat(system: str, user: str, *, max_tokens: int, temperature: float, timeout: float, opener,
                 agent: str | None) -> str:
    body = {"model": model_name(agent=agent), "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens, "temperature": temperature}
    req = urllib.request.Request(GEMINI_URL + "/chat/completions", data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + gemini_key(agent)})
    try:
        try:
            data = send(req, min(timeout, 25), opener, agent)
        except urllib.error.HTTPError as e:
            # 404: this model name was retired. Unless the owner chose the model, find one the key may use, once.
            if e.code != 404 or _agent_env("GEMINI_MODEL", agent) or "chat" in _picked:
                raise
            new = pick_model(list_models(gemini_key(agent), opener))
            if not new or new == body["model"]:
                raise
            _picked["chat"] = new
            body["model"] = new
            req = urllib.request.Request(req.full_url, data=json.dumps(body).encode("utf-8"), method="POST",
                                         headers=dict(req.header_items()))
            data = send(req, min(timeout, 25), opener, agent)
        count_tokens(agent, data.get("usage"))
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
    try:
        text = _chat(system, user, max_tokens=max_tokens, temperature=temperature, timeout=timeout, opener=opener,
                     agent=agent)
    except LLMUnavailable:
        note(agent, "fallback")
        raise
    note(agent, "ai")
    return text


def _chat(system: str, user: str, *, max_tokens: int, temperature: float, timeout: float, opener,
          agent: str | None) -> str:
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
