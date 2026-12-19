"""The one place the app calls Claude. Every AI agent goes through complete().

Off by default: the app runs in demo mode (code stand-ins in agents/demo.py) unless
GHA_USE_AI=1 is set in the environment or .env, and ANTHROPIC_API_KEY (or another
credential the anthropic SDK finds) is available. GHA_MODEL picks the model
(default claude-sonnet-5-5).

Agents take an optional `llm` callable with the same shape as complete(), so tests pass
a fake and never call the real API.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Optional

from agents import voice

DEFAULT_MODEL = "claude-sonnet-5-5"
# Models that accept server-side refusal fallbacks ("default" routes by refusal category).
FALLBACK_MODELS = {"claude-sonnet-5-5", "claude-opus-5-5", "claude-opus-5", "claude-fable-5-1", "claude-fable-5-2"}

Complete = Callable[[str, list], str]  # complete(system, messages) -> reply text

_client = None


class LLMError(Exception):
    """Claude could not answer (no key, network, refusal). Callers fall back to code."""


def enabled() -> bool:
    voice.load_dotenv()
    return os.environ.get("GHA_USE_AI") == "1"


def model() -> str:
    voice.load_dotenv()
    return os.environ.get("GHA_MODEL") or DEFAULT_MODEL


def default_client():
    global _client
    if _client is None:
        import anthropic

        voice.load_dotenv()
        _client = anthropic.Anthropic()
    return _client


def complete(system: str, messages: list, *, client: Optional[Any] = None, max_tokens: int = 4096) -> str:
    """Send one request and return the reply's text. Raises LLMError on any failure."""
    import anthropic

    name = model()
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if name in FALLBACK_MODELS else {}
    try:
        c = client or default_client()
        resp = c.beta.messages.create(model=name, max_tokens=max_tokens, system=system, messages=messages, **extra)
    except anthropic.AnthropicError as e:
        raise LLMError(f"Claude call failed: {type(e).__name__}") from e
    if resp.stop_reason == "refusal":
        raise LLMError("Claude declined the request.")
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
