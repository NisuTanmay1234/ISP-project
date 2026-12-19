"""Coordinator: passes one case between the agents, in order, through the contracts in agents/models.py.

Step 1 conversation, each turn:
  intake (asks, reads answers, catches contradictions)  →  triage (scam type, urgency, rule regime)
  →  guidance (what to do now, safety-checked)  →  back to the browser.
Later steps ask for advice (guidance + documents checklist) from the confirmed answers.
Every agent's output is validated by its pydantic model; nothing the person didn't say is added.
"""
from __future__ import annotations

from datetime import datetime

from agents import documents, guidance, intake, review, triage
from agents.models import TriageResult


def _when(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value if "T" in value else value + "T12:00") if value else None
    except ValueError:
        return None


def classify(scam_type: str, coerced: str, when: str, story: str, now: datetime) -> TriageResult | None:
    """Triage with what we know. Without a date there is no urgency to compute, so None."""
    dt = _when(when)
    if dt is None or dt > now:
        return None
    return triage.triage(scam_type or "Other", coerced == "yes", dt, now, story)[0]


def intake_turn(messages: list[dict], lang: str, now: datetime) -> dict:
    r = intake.turn(messages, lang, now)
    f = {k: str(v.get("value", "")) for k, v in r["fields"].items()}
    tri = classify(f.get("scam_type", ""), f.get("coerced", ""), f.get("datetime", ""), f.get("story", ""), now)
    r["urgent"] = bool(tri and tri.urgency == "high")
    last_agent = next((m.get("slot") for m in reversed(messages) if m.get("role") == "agent"), None)
    if r["done"] and last_agent not in (None, "more"):  # the conversation just finished: say what to do now
        g = guidance.advise(tri, lang, f.get("payment", ""))
        r["guidance"] = g.model_dump()
        r["reply"] += "\n\n" + g.headline + ":\n" + "\n".join("• " + s for s in g.steps[:3])
    if not guidance.is_safe(r["reply"]):  # a quoted answer must never make the assistant say something unsafe
        r["reply"] = intake.Q.get(r["slot"], intake.UPDATED)[1 if lang == "hi" else 0]
    return r


def advice(about: dict, lang: str, now: datetime) -> dict:
    when = about.get("datetime") or about.get("when_date") or ""
    tri = classify(about.get("scam_type", ""), about.get("coerced", ""), when, about.get("story", ""), now)
    return {"guidance": guidance.advise(tri, lang, about.get("payment_method", "")).model_dump(),
            "documents": documents.checklist(about.get("scam_type", ""), lang),
            "urgency": tri.urgency if tri else None}


def review_summary(values: dict, lang: str, now: datetime) -> dict:
    issues = review.check(values, now, lang)
    return {"ok": not any(i.level == "error" for i in issues), "issues": [i.model_dump() for i in issues]}
