"""Coordinator: passes one case between the agents, in order, through the contracts in agents/shared/models.py.

Step 1 conversation, each turn:
  intake (asks, reads answers, catches contradictions)  →  triage (scam type, urgency, rule regime)
  →  guidance (what to do now, safety-checked)  →  back to the browser.
Later steps ask for advice (guidance + documents checklist) from the confirmed answers.
Every agent's output is validated by its pydantic model; nothing the person didn't say is added.
"""
from __future__ import annotations

from datetime import datetime

from agents.documents import documents
from agents.guidance import guidance
from agents.intake import intake
from agents.review import review
from agents.shared import demo
from agents.shared.models import TriageResult
from agents.triage import triage


def _when(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value if "T" in value else value + "T12:00") if value else None
    except ValueError:
        return None


def classify(scam_type: str, coerced: str, when: str, story: str, now: datetime, use_ai: bool = True) -> TriageResult | None:
    """Triage with what we know. Without a date there is no urgency to compute, so None.
    During the chat (use_ai=False) only the code rules run, so a turn never waits for the AI."""
    dt = _when(when)
    if dt and "T" not in when and dt.date() == now.date():
        dt = min(dt, now)  # "today" with no time, said before noon
    if dt is None or dt > now:
        return None
    if not use_ai:
        return demo.triage(scam_type or "Other", coerced == "yes", dt, now)
    return triage.triage(scam_type or "Other", coerced == "yes", dt, now, story)[0]


def intake_turn(messages: list[dict], lang: str, now: datetime) -> dict:
    hi = 1 if lang == "hi" else 0
    r = intake.turn(messages, lang, now)
    f = {k: str(v.get("value", "")) for k, v in r["fields"].items()}
    tri = classify(f.get("scam_type", ""), f.get("coerced", ""), f.get("datetime", ""), f.get("story", ""), now, use_ai=False)
    r["urgent"] = bool(tri and tri.urgency == "high")
    last_agent = intake._base(next((m.get("slot") for m in reversed(messages) if m.get("role") == "agent"), None))
    said_urgent = any(u[:40] in str(m.get("text")) for m in messages if m.get("role") == "agent" for u in intake.URGENT_NOW + intake.URGENT_SOON)
    if r["urgent"] and not r["done"] and not said_urgent and messages:  # the 1930 advice as soon as we know it is urgent
        r["parts"].insert(len(r["parts"]) - 1, [(intake.URGENT_NOW if "T" in f["datetime"] and tri.hours_since_loss <= 3 else intake.URGENT_SOON)[hi]] * 2)
    if r["done"] and last_agent not in (None, "more"):  # the conversation just finished: say what to do now
        g = guidance.advise(tri, lang, f.get("payment", ""))
        r["guidance"] = g.model_dump()
        head = "" if g.steps and g.steps[0].startswith(g.headline) else g.headline  # no "Report it today: • Report it today: …"
        r["parts"].append([(head + ":\n" if head else "") + "\n".join("• " + s for s in g.steps[:3]),
                           (head + ". " if head else "") + " ".join(g.steps[:3])])
    intake.finish(r, hi)
    if not guidance.is_safe(r["reply"]):  # a quoted answer must never make the assistant say something unsafe
        q = intake.Q.get(intake._base(r["slot"]), intake.UPDATED)[hi]
        r["parts"] = [[q, q]]
        intake.finish(r, hi)
    del r["parts"]
    return r


def advice(about: dict, lang: str, now: datetime) -> dict:
    when = about.get("datetime") or about.get("when_date") or ""
    tri = classify(about.get("scam_type", ""), about.get("coerced", ""), when, about.get("story", ""), now)
    return {"guidance": guidance.advise(tri, lang, about.get("payment_method", "")).model_dump(),
            "documents": documents.checklist(about.get("scam_type", ""), lang),
            "urgency": tri.urgency if tri else None}


def ask(question: str, lang: str, case: dict | None) -> dict:
    """The question assistant (#109): a cited answer from the knowledge base, or general help, or a refusal."""
    from agents.rag import assistant
    return assistant.ask(question, lang, case).model_dump()


def review_summary(values: dict, lang: str, now: datetime) -> dict:
    issues = review.check(values, now, lang)
    return {"ok": not any(i.level == "error" for i in issues), "issues": [i.model_dump() for i in issues]}
