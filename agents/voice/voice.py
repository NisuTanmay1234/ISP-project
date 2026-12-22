"""Voice assistant ("PaiseBodyguard"): server side of the OpenAI Realtime connection.

The browser talks to OpenAI over WebRTC, but never sees the permanent API key. It asks this
server for a short-lived client secret (ek_...), which the server mints with the key from
.env. The session the secret is bound to carries the persona, the safety rules, the dated
rulebook and the tools; the browser cannot change them. See docs/adr/011.

Standard library only (urllib), so the app still needs nothing beyond pydantic.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPT = ROOT / "prompts" / "voice_assistant.md"            # in the app: guides the seven steps
BOOTH_PROMPT = ROOT / "prompts" / "voice_booth.md"          # on the booth website: explains the project
CONTEXTS = ("app", "website")
RULEBOOK = ROOT / "rules" / "rulebook.json"
CLIENT_SECRETS_URL = "https://api.openai.com/v1/realtime/client_secrets"

DEFAULT_MODEL = "gpt-realtime-2.1"
DEFAULT_VOICE = "marin"
DEFAULT_TRANSCRIBE = "gpt-transcribe"
SECRET_TTL_SECONDS = 600  # the secret only has to last until the browser connects


class VoiceError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Read KEY=VALUE lines from .env into the environment (existing variables win)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


def settings() -> dict:
    load_dotenv()
    return {
        "api_key": os.environ.get("OPENAI_API_KEY", "").strip(),
        "model": os.environ.get("OPENAI_REALTIME_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
        "voice": os.environ.get("OPENAI_REALTIME_VOICE", DEFAULT_VOICE).strip() or DEFAULT_VOICE,
        "transcribe": os.environ.get("OPENAI_TRANSCRIBE_MODEL", DEFAULT_TRANSCRIBE).strip() or DEFAULT_TRANSCRIBE,
    }


def status() -> dict:
    s = settings()
    return {"configured": bool(s["api_key"]), "model": s["model"], "voice": s["voice"]}


# ---------- Which voice assistant the pages load (ADR 012) ----------
# VOICE_PROVIDER=anvevoice (default): the AnveVoice widget, free plan, configured in its dashboard.
# VOICE_PROVIDER=openai: PaiseBodyguard on the OpenAI Realtime API (above).
# VOICE_PROVIDER=none: no voice assistant.
ANVEVOICE_LOADER = "https://anvevoice.app/embed.js"
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def provider() -> str:
    load_dotenv()
    p = os.environ.get("VOICE_PROVIDER", "anvevoice").strip().lower()
    return p if p in ("anvevoice", "openai", "local", "none") else "anvevoice"


def anvevoice_embed_id() -> str:
    """The public embed id from the AnveVoice dashboard, or "" if missing or malformed."""
    load_dotenv()
    raw = os.environ.get("ANVEVOICE_EMBED_ID", "").strip()
    m = re.search(r"embedId=([0-9a-fA-F-]{36})", raw)  # also accept the whole script tag or URL pasted in
    raw = m.group(1) if m else raw
    return raw if UUID_RE.match(raw) else ""


def provider_summary() -> str:
    p = provider()
    if p == "anvevoice":
        eid = anvevoice_embed_id()
        return f"AnveVoice (embed …{eid[-4:]})" if eid else "off: add ANVEVOICE_EMBED_ID to .env (AnveVoice)"
    if p == "openai":
        st = status()
        return f"PaiseBodyguard on OpenAI ({st['model']})" if st["configured"] else "off: add OPENAI_API_KEY to .env"
    if p == "local":
        st = local_status()
        return (f"PaiseBodyguard, local and free ({local_url()})" if st["configured"]
                else f"can't reach the local engine at {local_url()} ({st.get('reason')}). "
                     "Is scripts/local_voice/run.sh running in another window?")
    return "off (VOICE_PROVIDER=none)"


def loader_js() -> str:
    """JavaScript that the app and the booth website include to load the chosen assistant.

    The AnveVoice embed id is public by design (it identifies the widget, like a site key), so it is
    fine in the page. No secret is ever written here.
    """
    p = provider()
    if p == "anvevoice":
        eid = anvevoice_embed_id()
        if not eid:
            return "/* voice assistant off: no ANVEVOICE_EMBED_ID in .env */\n"
        src = f"{ANVEVOICE_LOADER}?embedId={eid}"
        return ("(function () {\n"
                "  if (document.querySelector('script[data-gha-voice]') || /[?&]embed=1/.test(location.search)) return;\n"
                "  var s = document.createElement('script');\n"
                f"  s.src = {json.dumps(src)};\n"
                "  s.defer = true; s.async = true; s.setAttribute('data-gha-voice', 'anvevoice');\n"
                "  s.onerror = function () {};\n"
                "  document.body.appendChild(s);\n"
                "  document.documentElement.setAttribute('data-voice', 'anvevoice');\n"
                "})();\n")
    if p in ("openai", "local"):
        return ("(function () {\n"
                "  if (document.querySelector('script[data-gha-voice]') || /[?&]embed=1/.test(location.search)) return;  // inside the site: the site has its own\n"
                f"  window.GHA_VOICE_PROVIDER = {json.dumps(p)};\n"
                "  var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/voice.css'; document.head.appendChild(l);\n"
                f"  var s = document.createElement('script'); s.src = '/voice.js'; s.setAttribute('data-gha-voice', {json.dumps(p)});\n"
                "  document.body.appendChild(s);\n"
                f"  document.documentElement.setAttribute('data-voice', {json.dumps(p)});\n"
                "})();\n")
    return "/* Voice assistant switched off (VOICE_PROVIDER=none). */\n"


def rules_text() -> str:
    rules = json.loads(RULEBOOK.read_text(encoding="utf-8"))["rules"]
    return "\n".join(
        f"- {r['text']} (Source: {r['source']}; in force from {r['effective_date']}"
        f"{'' if r.get('verified') else '; not yet verified'}.)"
        for r in rules
    )


def instructions(context: str = "app") -> str:
    app = PROMPT.read_text(encoding="utf-8").replace("{{RULES}}", rules_text())
    if context != "website":
        return app
    # The website shares the app's safety rules, India facts and dated rules, word for word.
    shared = app[app.index("## Safety: never do these"):]
    shared = shared.replace("Do not ask them to read out their payment details. Tell them to type the details into the app's boxes instead.",
                            "Do not ask visitors for any payment details; the sandbox uses made-up sample cases only.")
    return BOOTH_PROMPT.read_text(encoding="utf-8").replace("{{SHARED}}", shared)


# Tools the assistant may call. They run in the browser (web/voice.js) and can only read the
# person's progress, go BACK to a step already reached, highlight a control, or open the
# help contacts. None of them can fill a field, tick a box or press Continue.
STEP_TARGETS = ["continue", "chat_box", "review_summary", "call_1930", "scam_questions", "upload", "sms_box",
                "type_instead", "highlighted_fields", "ack_number", "documents", "read_both_checkbox",
                "deadlines", "help"]

TOOLS = [
    {
        "type": "function",
        "name": "get_progress",
        "description": "Which of the seven steps the person is on, which steps they have reached, and what is "
                       "still needed before Continue unlocks. Returns no personal or payment details.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "go_to_step",
        "description": "Take the person back to a step they have already reached, for example to fix an answer. "
                       "Moving forward is refused: they must finish the current step themselves.",
        "parameters": {
            "type": "object",
            "properties": {"step": {"type": "integer", "minimum": 1, "maximum": 7}},
            "required": ["step"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "point_to",
        "description": "Scroll to and briefly highlight a control on the current screen, so the person can find it "
                       "and use it themselves. It never presses or fills anything.",
        "parameters": {
            "type": "object",
            "properties": {"target": {"type": "string", "enum": STEP_TARGETS}},
            "required": ["target"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "open_help_contacts",
        "description": "Open the help contacts: 1930, cybercrime.gov.in, the bank's fraud line, 112 and the RBI "
                       "complaint portal. Use when they want a person or are in danger.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function",
        "name": "ask_knowledge_base",
        "description": "Look up the answer to the person's question in the app's reviewed knowledge base (official "
                       "rules and the app's guidance), with their own deadline filled in by the app. Use it before "
                       "answering any question about rules, deadlines, compensation, documents or what to do. Read "
                       "the answer as it comes; if its label says general advice, say so. Only reads; changes nothing.",
        "parameters": {"type": "object", "properties": {"question": {"type": "string", "maxLength": 500}},
                       "required": ["question"], "additionalProperties": False},
    },
]


# Booth website tools: only look at and move around the site's own tabs.
SITE_SECTIONS = ["overview", "how", "try", "evidence", "team"]
SITE_TARGETS = ["try_button", "open_app", "demo_video", "agent_steps", "app_screens", "human_approval", "example_run",
                "sandbox", "walkthrough_video", "synthetic_warning", "results", "what_it_gets_wrong",
                "controls_and_limits", "disclaimer", "team_members", "qr_code", "repo_link", "sign_in"]
SITE_TOOLS = [
    {
        "type": "function", "name": "get_page",
        "description": "Which tab of the booth website the visitor is looking at, and the list of tabs.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "type": "function", "name": "read_section",
        "description": "The text of one tab of the website (overview, how, try, evidence, team). Use it before stating "
                       "any fact, number or name about the project, so answers come from the site.",
        "parameters": {"type": "object", "properties": {"section": {"type": "string", "enum": SITE_SECTIONS}},
                       "required": ["section"], "additionalProperties": False},
    },
    {
        "type": "function", "name": "open_section",
        "description": "Show a tab of the website to the visitor.",
        "parameters": {"type": "object", "properties": {"section": {"type": "string", "enum": SITE_SECTIONS}},
                       "required": ["section"], "additionalProperties": False},
    },
    {
        "type": "function", "name": "point_to",
        "description": "Open the right tab and briefly highlight something on it, so the visitor can find it.",
        "parameters": {"type": "object", "properties": {"target": {"type": "string", "enum": SITE_TARGETS}},
                       "required": ["target"], "additionalProperties": False},
    },
]


def session_config(s: dict | None = None, context: str = "app") -> dict:
    s = s or settings()
    context = context if context in CONTEXTS else "app"
    return {
        "type": "realtime",
        "model": s["model"],
        "instructions": instructions(context),
        "output_modalities": ["audio"],  # the spoken answer also arrives as a transcript, shown as text
        "audio": {
            "input": {
                "noise_reduction": {"type": "near_field"},
                # Language left open on purpose: people speak English, Hindi or both.
                "transcription": {"model": s["transcribe"]},
                "turn_detection": {"type": "semantic_vad", "eagerness": "auto",
                                   "create_response": True, "interrupt_response": True},
            },
            "output": {"voice": s["voice"]},
        },
        "tools": SITE_TOOLS if context == "website" else TOOLS,
        "tool_choice": "auto",
        "max_output_tokens": 1024,
    }


class RateLimiter:
    """Small in-memory limit on minted secrets: per client and overall. Enough for a booth laptop."""

    def __init__(self, per_client: int = 6, per_client_window: int = 60, total: int = 120, total_window: int = 3600):
        self.per_client, self.per_client_window = per_client, per_client_window
        self.total, self.total_window = total, total_window
        self.hits: dict[str, list[float]] = {}
        self.all: list[float] = []
        self.lock = threading.Lock()

    def allow(self, client: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        with self.lock:
            mine = [t for t in self.hits.get(client, []) if now - t < self.per_client_window]
            self.all = [t for t in self.all if now - t < self.total_window]
            if len(mine) >= self.per_client or len(self.all) >= self.total:
                self.hits[client] = mine
                return False
            mine.append(now)
            self.all.append(now)
            self.hits[client] = mine
            return True


LIMITER = RateLimiter()


def mint_client_secret(opener=urllib.request.urlopen, context: str = "app") -> dict:
    """Ask OpenAI for an ephemeral client secret bound to our session config.

    Returns only what the browser needs. The permanent key never leaves this function.
    """
    s = settings()
    if not s["api_key"]:
        raise VoiceError(503, "The voice assistant isn't switched on yet: add OPENAI_API_KEY to the .env file "
                              "and restart the server.")
    body = json.dumps({
        "expires_after": {"anchor": "created_at", "seconds": SECRET_TTL_SECONDS},
        "session": session_config(s, context),
    }).encode("utf-8")
    req = urllib.request.Request(CLIENT_SECRETS_URL, data=body, method="POST", headers={
        "Authorization": f"Bearer {s['api_key']}",
        "Content-Type": "application/json",
    })
    try:
        with opener(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
        except Exception:  # noqa: BLE001 - the body is optional
            pass
        if e.code == 401:
            raise VoiceError(502, "OpenAI rejected the API key in .env. Check OPENAI_API_KEY.")
        if e.code == 429:
            if any(w in detail.lower() for w in ("quota", "billing", "credit")):
                raise VoiceError(503, "The OpenAI account has no credit left. Add credit under Billing on "
                                      "platform.openai.com, wait a few minutes, then try again.")
            raise VoiceError(503, "OpenAI is limiting requests right now. If this is a new account, add credit "
                                  "under Billing on platform.openai.com; otherwise try again in a minute.")
        raise VoiceError(502, f"OpenAI could not start a voice session ({e.code}). {detail}".strip())
    except (urllib.error.URLError, TimeoutError, OSError):
        raise VoiceError(502, "Couldn't reach OpenAI. Check this computer's internet connection.")
    value = data.get("value") or (data.get("client_secret") or {}).get("value")
    if not value:
        raise VoiceError(502, "OpenAI answered without a session key.")
    return {"client_secret": value, "expires_at": data.get("expires_at"), "model": s["model"]}


# ---------- Local, free voice engine: Hugging Face speech-to-speech (ADR 013) ----------
# It runs on this computer (scripts/local_voice/run.sh) and speaks the OpenAI Realtime protocol, so the
# PaiseBodyguard dock connects to it the same way it connected to OpenAI, but with no key and no cloud.
# The browser reaches it through this server: the engine has no CORS support, and this keeps one origin.
DEFAULT_LOCAL_URL = "http://127.0.0.1:8765"
# Talk to the engine directly. On a Mac, urllib otherwise picks up the system proxy settings (common on
# university or office networks and with VPNs) and may send even 127.0.0.1 through that proxy, which fails.
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_direct_open = _DIRECT.open


def local_url() -> str:
    load_dotenv()
    url = os.environ.get("LOCAL_VOICE_URL", DEFAULT_LOCAL_URL).strip().rstrip("/") or DEFAULT_LOCAL_URL
    # Only a local engine: never forward the browser's audio offer to another machine by mistake.
    if not re.match(r"^http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$", url):
        return DEFAULT_LOCAL_URL
    return url


def local_status(opener=_direct_open) -> dict:
    """Is the local engine up? Asks /v1/pool, which every speech-to-speech release has (the released 1.1.0
    has no /v1/realtime/capabilities) and which claims no session."""
    try:
        with opener(urllib.request.Request(local_url() + "/v1/pool"), timeout=3) as r:
            pool = json.loads(r.read().decode("utf-8"))
        return {"configured": True, "provider": "local",
                "busy": bool(pool.get("size")) and pool.get("in_use", 0) >= pool.get("size", 1)}
    except Exception as e:  # noqa: BLE001 - not running, still loading, wrong port, or blocked
        reason = getattr(e, "reason", None) or getattr(e, "code", None) or e
        return {"configured": False, "provider": "local", "url": local_url(), "reason": str(reason)[:200],
                "error": "The local voice engine isn't running. Start it with scripts/local_voice/run.sh."}


LOCAL_PROMPT = ROOT / "prompts" / "voice_local.md"
LOCAL_CONTEXT = {
    "app": ("The app has 7 steps in order: 1 call 1930 and tick the box, 2 what happened, 3 add proof, "
            "4 check the payment details, 5 call script and the 14-digit acknowledgement number, 6 read both documents, "
            "7 your case. Guide, never act: the person must tick, type, confirm and press Continue themselves. "
            "Never suggest skipping a step or leaving a required field empty. Use get_progress to see their step, "
            "point_to to highlight a control, go_to_step only to go back, open_help_contacts for a person or danger, "
            "ask_knowledge_base to answer a question about rules, deadlines or what to do."),
    "website": ("You are on the project's booth website. Explain what Golden Hour Assistant does, how it works, "
                "how it was tested and its limits. Before stating any number, result or name, call read_section for "
                "the tab that has it and use only what it says. Use open_section and point_to to show things. "
                "If a visitor has really just lost money, tell them to call 1930 first."),
}


def local_rules_text() -> str:
    rules = json.loads(RULEBOOK.read_text(encoding="utf-8"))["rules"]
    return "\n".join(f"- {r.get('short') or r['text']}" for r in rules)


def local_instructions(context: str = "app") -> str:
    """Short instructions for small local models: the same safety rules, about a quarter of the length."""
    text = LOCAL_PROMPT.read_text(encoding="utf-8")
    return text.replace("{{CONTEXT}}", LOCAL_CONTEXT.get(context, LOCAL_CONTEXT["app"])).replace("{{RULES}}", local_rules_text())


def local_session(context: str = "app") -> dict:
    """The session.update the dock sends once connected: persona, safety rules, rulebook and tools."""
    cfg = session_config(settings(), context)
    return {"type": "realtime", "instructions": local_instructions(context), "tools": cfg["tools"], "tool_choice": "auto",
            "audio": {"input": {"format": {"type": "audio/pcm", "rate": 24000}},
                      "output": {"format": {"type": "audio/pcm", "rate": 24000}}}}


def local_ws_url() -> str:
    """Where the browser opens its WebSocket: the engine on this computer (same as its own demo)."""
    return local_url().replace("http://", "ws://", 1) + "/v1/realtime"


# The engine has one conversation slot and frees it only when the WebRTC connection reports closed or
# failed. A visitor whose laptop sleeps or loses Wi-Fi could hold it for a long time, so the dock sends a
# heartbeat every 15 s and a hang-up when it ends; a call silent for STALE_AFTER_S can be taken over.
STALE_AFTER_S = 45
_CALLS: dict[str, float] = {}  # engine call id -> last heartbeat (time.time())
_CALLS_LOCK = threading.Lock()


def local_heartbeat(call_id: str) -> bool:
    with _CALLS_LOCK:
        if call_id in _CALLS:
            _CALLS[call_id] = time.time()
            return True
    return False


def local_hangup(call_id: str, opener=_direct_open) -> None:
    with _CALLS_LOCK:
        known = _CALLS.pop(call_id, None) is not None
    if not known or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", call_id):
        return
    try:
        opener(urllib.request.Request(f"{local_url()}/v1/realtime/calls/{call_id}", method="DELETE"), timeout=5).close()
    except Exception:  # noqa: BLE001 - already gone is fine
        pass


def release_stale_calls(opener=_direct_open, now: float | None = None) -> int:
    """Hang up engine calls whose browser has gone quiet (no heartbeat for STALE_AFTER_S). Returns how many."""
    now = time.time() if now is None else now
    try:
        with opener(urllib.request.Request(local_url() + "/v1/pool"), timeout=3) as r:
            pool = json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return 0
    released = 0
    for unit in pool.get("units", []):
        sid = unit.get("session_id")
        if not sid:
            continue
        with _CALLS_LOCK:
            seen = _CALLS.get(sid)
        if seen is None or now - seen > STALE_AFTER_S:  # unknown to us, or silent
            with _CALLS_LOCK:
                _CALLS[sid] = now  # make the hang-up below go through
            local_hangup(sid, opener)
            released += 1
    return released


def local_call(offer_sdp: str, opener=_direct_open, _retry: bool = True) -> tuple[str, str]:
    """Pass the browser's WebRTC offer to the local engine. Returns (answer SDP, engine call id)."""
    if "v=0" not in offer_sdp[:200]:
        raise VoiceError(400, "That isn't a WebRTC offer.")
    req = urllib.request.Request(local_url() + "/v1/realtime/calls", data=offer_sdp.encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/sdp"})
    try:
        with opener(req, timeout=30) as resp:
            answer = resp.read().decode("utf-8")
            location = (getattr(resp, "headers", None) or {}).get("Location", "") or ""
        call_id = location.rstrip("/").rsplit("/", 1)[-1] if location else ""
        if call_id:
            with _CALLS_LOCK:
                _CALLS[call_id] = time.time()
        return answer, call_id
    except urllib.error.HTTPError as e:
        if e.code == 503:
            if _retry and release_stale_calls(opener):
                for _ in range(10):  # give the engine a moment to free the slot
                    time.sleep(0.5)
                    try:
                        return local_call(offer_sdp, opener, _retry=False)
                    except VoiceError as again:
                        if "Someone else" not in again.message:
                            raise
                raise VoiceError(503, "PaiseBodyguard is still finishing the last conversation. Try again in a few seconds.")
            raise VoiceError(503, "Someone else is talking to PaiseBodyguard on this computer right now. "
                                  "End that conversation, or wait a moment and try again.")
        if e.code == 501:
            raise VoiceError(503, "The local voice engine was installed without WebRTC. Re-run scripts/local_voice/setup_mac.sh.")
        raise VoiceError(502, f"The local voice engine refused the connection ({e.code}).")
    except (urllib.error.URLError, TimeoutError, OSError):
        raise VoiceError(503, "The local voice engine isn't running. Start it with scripts/local_voice/run.sh "
                              "(the first start downloads the free models and can take a few minutes).")
