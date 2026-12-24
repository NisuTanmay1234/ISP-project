"""Golden Hour Assistant: local web server for the seven-step case flow.

Run:  python3 server.py            -> http://localhost:8000
      python3 server.py --port 8080

Serves the web app in web/ and a small JSON API around the agents. Needs only Python 3.11+
and pydantic. Every step's rules are checked again here (agents/shared/validation.py), so a step
cannot be skipped by calling the API directly. Demo mode: synthetic cases, no API key.
"Today" is always the real date and time in India.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from pydantic import ValidationError

import hashlib
import threading

from agents.shared import supabase_store

_AUTH_CONTEXT = threading.local()

from agents import coordinator
from agents.documents import documents
from agents.drafting import checker as checker_agent
from agents.drafting import drafter as drafter_agent
from agents.drafting import prechecks
from agents.intake import intake
from agents.shared import demo, llm, study, validation
from agents.shared.models import Attachment, CaseFile, ExtractedField, ExtractedRecord
from agents.tracker import tracker
from agents.triage import triage as triage_agent
from agents.voice import sarvam, voice

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
SITE = ROOT / "site"
IST = timezone(timedelta(hours=5, minutes=30), "IST")
MAX_BODY = 8 * 1024 * 1024  # screenshots are read in the browser; we only get a flag
STEP_NAMES = ["Your story", "What happened", "Add proof", "Check details", "Report it", "Documents",
              "Your case"]


def now() -> datetime:
    """The real date and time in India. GHA_TEST_NOW fixes it for the tests; the hosted site ignores it."""
    fixed = os.environ.get("GHA_TEST_NOW")
    if fixed and not os.environ.get("VERCEL"):
        return datetime.fromisoformat(fixed)
    return datetime.now(IST).replace(tzinfo=None, second=0, microsecond=0)


class ApiError(Exception):
    def __init__(self, status: int, message: str, errors: dict | None = None):
        super().__init__(message)
        self.status, self.message, self.errors = status, message, errors or {}


def require(errors: dict, step: int) -> None:
    if errors:
        raise ApiError(422, f"Step {step} ({STEP_NAMES[step - 1]}) is not complete.", errors)


# ---------- read the proof (step 3) ----------

def field_view(f: ExtractedField | None, value: str | None = None) -> dict:
    if f is None:
        return {"value": "", "status": "missing", "confidence": 0}
    return {"value": value if value is not None else f.value,
            "status": "clear" if f.confidence >= 0.8 else "check", "confidence": f.confidence}


def record_view(rec: ExtractedRecord) -> dict:
    dt = demo.parse_sms_datetime(rec.txn_datetime.value) if rec.txn_datetime else None
    view = {
        "amount": field_view(rec.amount_inr),
        "datetime": field_view(rec.txn_datetime, f"{dt:%Y-%m-%dT%H:%M}" if dt else None),
        "bank": field_view(rec.bank),
        "utr": field_view(rec.utr),
        "payee": field_view(rec.payee_handle, demo.mask(rec.payee_handle.value, account=True) if rec.payee_handle else None),
    }
    if rec.txn_datetime and dt is None:
        raw = rec.txn_datetime.value
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):  # the SMS has the date but not the time
            view["datetime"] = {"value": f"{raw}T00:00", "status": "missing", "confidence": 0.5,
                                "note": "The SMS has the date but not the time. Please set the time."}
        else:
            view["datetime"] = {"value": "", "status": "missing", "confidence": 0}
    return view


def api_read(body: dict) -> dict:
    kind = body.get("kind")
    if kind == "sample":
        sample = demo.all_samples(now().date()).get(body.get("sample_id"))
        if not sample:
            raise ApiError(404, "No sample with that name.")
        text, bank_hint = sample["sms"], sample["bank"]
    elif kind == "sms":
        text, bank_hint = (body.get("text") or "")[:3000], None
        require(validation.step3({"kind": "sms", "text": text}), 3)
    elif kind in ("image", "manual"):
        require(validation.step3({"kind": kind, "has_image": body.get("has_image")}), 3)
        ocr_text = (body.get("text") or "")[:4000] if kind == "image" else ""
        if ocr_text.strip():
            # Text read from the screenshot in the browser (tesseract.js). Same reader as an SMS, but every
            # field it finds is marked "please check": the person confirms each one against the screenshot.
            ocr_text = demo.normalize_ocr(ocr_text)
            rec = demo.read_sms(ocr_text)
            fields = record_view(rec)
            for v in fields.values():
                if v["status"] == "clear":
                    v["status"] = "check"
            found = sum(1 for v in fields.values() if v["value"])
            return {"fields": fields, "evidence_text": "", "scam_signs": shown_signs(ocr_text), "readable": found > 0,
                    "note": (f"Read {found} of 5 details from your screenshot. Check each one against it." if found
                             else "We couldn't find payment details in the screenshot. Type them from it.")}
        empty = {"value": "", "status": "missing", "confidence": 0}
        return {"fields": {k: dict(empty) for k in ("amount", "datetime", "bank", "utr", "payee")},
                "evidence_text": "", "scam_signs": [], "readable": False,
                "note": "We couldn't read the screenshot here. Type the details from it." if kind == "image" else ""}
    else:
        raise ApiError(400, "Unknown kind of proof.")
    rec = demo.read_sms(text, bank_hint)
    readable = rec.amount_inr is not None or rec.utr is not None
    return {"fields": record_view(rec), "evidence_text": intake.scrub(text)[0], "scam_signs": shown_signs(text),
            "readable": readable,
            "note": "" if readable else "We couldn't find payment details in this text."}


# ---------- drafts and checks (steps 4–6) ----------

def confirmed(body: dict) -> tuple[dict, dict, datetime, int]:
    about, details = body.get("about") or {}, body.get("details") or {}
    require(validation.step2(about, now().date()), 2)
    require(validation.step3(body.get("proof") or {}), 3)
    require(validation.step4(details, now()), 4)
    dt = validation.parse_txn_datetime(details["datetime"])
    return about, details, dt, prechecks.parse_amount(details["amount"])


def code_problems(pack, lines: dict, amount: int, utr: str, story: str = "", payee: str = "") -> list[str]:
    """The code checks (agents/drafting/prechecks.py) over every finished draft. They always run.
    The story, the payee and the scam-type labels are quoted, not the app's words: the unsafe-word check skips them."""
    quoted = (story, payee, demo.mask(payee, account=True), *demo.SCAM_TYPES)
    texts = {
        "call script": pack.call_script,
        "Hindi call script": "\n".join(x["text"] for x in lines["hi"]),
        "NCRP fields": "\n".join(pack.ncrp_fields.values()),
        "bank letter": pack.bank_letter,
    }
    problems = []
    for label, text in texts.items():
        problems += [f"{label}: {p}" for p in prechecks.check_draft_text(text, amount, utr, allowed=story, quoted=quoted)]
    return problems


def missing_facts(texts: dict, amount: int, utr: str) -> list[str]:
    """The AI texts on their own must state the amount and UTR (prompts/drafter.md). The template fields
    around them (UTR field, letter subject) state both anyway, so the whole-document check can't see this."""
    return [f"AI {name}: {p}" for name, text in texts.items()
            for p in prechecks.check_draft_text(text, amount, utr) if "does not state the confirmed" in p]


def wrong_channel(texts: dict, paid_by: str, story: str = "") -> list[str]:
    """The AI texts may name only the confirmed payment method: "UPI" for a card, net-banking or unknown payment is
    a false statement in a complaint. Words quoted from the person's own story are theirs, not the AI's."""
    if paid_by == "UPI":
        return []
    return [f"AI {name}: names UPI, but the payment method is {paid_by}" for name, text in texts.items()
            if re.search(r"\bUPI\b", text.replace(story, "") if story else text)]


# AI-written texts per set of facts, so the drafts saved with the case are the ones the person read.
_AI_TEXTS: dict[str, dict | None] = {}


def ai_texts(pack, lines: dict, facts: dict, story: str, amount: int, utr: str, payee: str = "") -> tuple[dict | None, dict]:
    """Drafter (local model) → separate Checker (local model) + code checks; one redraft; else templates."""
    key = hashlib.sha256(json.dumps([facts, story], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    if key in _AI_TEXTS:
        used = "saved" if _AI_TEXTS[key][0] else "fallback"  # drafted and checked earlier for these same facts
        llm.note("drafter", used)
        llm.note("checker", used)
        return _AI_TEXTS[key]
    info = {"mode": "ai", "model": llm.model_name(agent="drafter"), "drafter": "ai", "checker": "code + ai", "redrafted": False}
    result: tuple[dict | None, dict]
    try:
        texts = drafter_agent.write_texts(facts, story)
        for attempt in (1, 2):
            candidate = drafter_agent.apply_texts(pack, texts)
            code_p = code_problems(candidate, lines, amount, utr, story, payee) + missing_facts(texts, amount, utr) + \
                wrong_channel(texts, facts.get("paid_by", "UPI"), story) + \
                [f"AI text: {p}" for t in texts.values()
                 for p in prechecks.check_ai_text(t, facts, amount, utr, demo.drop_orders(story))]
            verdict = checker_agent.check(facts, {"NCRP description": texts["description"], "bank letter": candidate.bank_letter},
                                          story)
            if not code_p and verdict.passed:
                info["redrafted"] = attempt == 2
                result = (texts, info)
                break
            if attempt == 1:
                texts = drafter_agent.write_texts(facts, story, code_p + verdict.problems)
        else:
            llm.note("drafter", "fallback")  # the AI draft failed the checks twice: the template is used
            result = (None, {**info, "drafter": "template (the AI draft failed the check twice)"})
    except (llm.LLMUnavailable, ValueError, TypeError, KeyError):
        llm.note("drafter", "fallback")
        result = (None, {**info, "mode": "code", "drafter": "template (the local AI didn't answer)", "checker": "code"})
    _AI_TEXTS[key] = result
    return result


def source_for(proof: dict) -> str:
    """Where the confirmed details came from, for the case record."""
    kind = (proof or {}).get("kind")
    return "sms" if kind in ("sms", "sample") else "screenshot" if kind == "image" else "typed"


def shown_signs(text: str) -> list[dict]:
    """Scam signs in the proof, with each quote as the browser may show it: an OTP/PIN/CVV hidden, accounts masked."""
    return [{**s, "quote": intake.scrub(s["quote"])[0]} for s in demo.scam_signs(text)]


def safe_story(story: str, utr: str = "", ack: str | None = None) -> str:
    """The story as drafts and cases get it: an OTP/PIN/CVV code typed into a story box is hidden (intake.redact,
    as the voice/text intake already does) and account numbers are masked, so neither reaches a draft or a case."""
    return demo.mask(intake.redact(story)[0], keep=(utr, ack or ""))


def build_drafts(about: dict, details: dict, dt: datetime, amount: int, ack: str | None = None,
                 source: str = "typed") -> dict:
    utr = "" if details.get("utr_missing") else re.sub(r"\D", "", details.get("utr") or "")
    payee = "" if details.get("payee_unknown") else (details.get("payee") or "").strip()
    coerced = about.get("coerced") == "yes"
    story = safe_story(about.get("story") or "", utr, ack)
    tri, tri_info = triage_agent.triage(about["scam_type"], coerced, dt, now(), story)
    name, phone = (about.get("name") or "").strip(), (about.get("phone") or "").strip()
    channel = demo.payment_channel(about.get("payment_method") or "", payee)  # the documents name only this channel
    pack = demo.draft(name, phone, amount, utr, dt, details["bank"], payee, tri, story,
                      ack=ack, account_last4=(details.get("account_last4") or "").strip(), payment_method=channel)
    lines = demo.call_script_lines(amount, utr, dt, details["bank"], payee, coerced, name, phone, channel)

    agents_info = {"mode": "code", "drafter": "template", "checker": "code", "signals": tri_info["signals"],
                   "triage": tri_info["agent"]}
    # The Drafter and the separate Checker both need a model; if either is missing, the templates are used.
    if llm.available("drafter") and llm.available("checker"):
        facts = {"amount": f"₹{prechecks.fmt_inr(amount)}", "date_time": f"{dt:%d %B %Y, %H:%M}", "bank": details["bank"],
                 "utr": utr or "not yet known", "paid_to": demo.mask(payee, account=True) or "not known",
                 "paid_by": channel or "not known",
                 "scam_type": tri.scam_type, "forced_to_pay": coerced}
        texts, info = ai_texts(pack, lines, facts, story, amount, utr, payee)
        agents_info.update(info)
        if texts:
            pack = drafter_agent.apply_texts(pack, texts)

    problems = code_problems(pack, lines, amount, utr, story, payee)

    def found(*kinds: str) -> bool:  # by the kind of problem only, not by words quoted from the draft
        return any(f"The draft {k}" in p for p in problems for k in kinds)
    checks = [
        {"label": f"Amount matches ₹{prechecks.fmt_inr(amount)}",
         "ok": not found("mentions a different amount", "does not state the confirmed amount")},
        {"label": "UTR and bank match" if utr else "UTR marked as not yet known",
         "ok": not found("mentions a different reference number", "does not state the confirmed UTR")},
        {"label": "No OTP, PIN or fee requests",
         "ok": not found("mentions OTP", "mentions PIN", "mentions a password", "mentions a CVV",
                         "asks for a fee")},
        {"label": "No promise of getting money back", "ok": not found("promises recovery")},
    ]
    if agents_info.get("checker") == "code + ai" and agents_info.get("drafter") == "ai":
        checks.append({"label": "A second accuracy check agrees", "ok": True})
    return {
        "triage": tri.model_dump(),
        "call_script": lines,
        "ncrp_fields": pack.ncrp_fields,
        "bank_letter": pack.bank_letter,
        "checks": checks,
        "agents": agents_info,
        "passed": not problems,
        "problems": problems,
        "pack": pack,
        "channel": channel,
        "record": ExtractedRecord(
            amount_inr=ExtractedField(value=str(amount), confidence=1.0, source=source),
            utr=ExtractedField(value=utr, confidence=1.0, source=source) if utr else None,
            txn_datetime=ExtractedField(value=f"{dt:%Y-%m-%d %H:%M}", confidence=1.0, source=source),
            bank=ExtractedField(value=details["bank"], confidence=1.0, source=source),
            payee_handle=ExtractedField(value=demo.mask(payee, account=True), confidence=1.0, source=source) if payee else None,
            missing_fields=[k for k, v in (("utr", utr), ("payee_handle", payee)) if not v],
        ),
    }


def public(d: dict) -> dict:
    return {k: v for k, v in d.items() if k not in ("pack", "record", "agents", "channel")}  # nothing internal reaches the page


def api_upload(body: dict, user: dict | None = None, token: str | None = None) -> dict:
    import base64
    import binascii
    try:
        data = base64.b64decode(str(body.get("data") or ""), validate=True)
    except (binascii.Error, ValueError):
        raise ApiError(400, "That file could not be read.")
    err = documents.check(str(body.get("name") or ""), data)
    if err:
        raise ApiError(400, err)
    if user and token and supabase_store.configured():
        kind = documents.kind_of(data)
        if not kind:
            raise ApiError(400, "Use a PNG, JPEG, WebP or PDF file.")
        try:
            return supabase_store.upload_evidence(user, token, str(body.get("name") or "file"), data, kind)
        except supabase_store.SupabaseError as e:
            raise ApiError(502, str(e))
    return documents.save(str(body.get("name") or "file"), data).model_dump()


def attachments_from(body: dict, user: dict | None = None, token: str | None = None) -> list[Attachment]:
    items = body.get("attachments") or []
    if not isinstance(items, list) or len(items) > documents.MAX_FILES:
        raise ApiError(400, f"Up to {documents.MAX_FILES} files can be added.")
    out = [Attachment.model_validate(a) for a in items]
    if user and token and supabase_store.configured():
        if not all(supabase_store.evidence_exists(user, token, a.model_dump()) for a in out):
            raise ApiError(400, "One of the added files is missing. Please add it again.")
    elif not all(documents.exists(a) for a in out):
        raise ApiError(400, "One of the added files is missing. Please add it again.")
    return out


def api_drafts(body: dict) -> dict:
    about, details, dt, amount = confirmed(body)
    ack = body.get("ack")
    if ack:
        ok, _ = tracker.check_ack_number(ack)
        ack = re.sub(r"\s", "", ack) if ok else None
    return public(build_drafts(about, details, dt, amount, ack, source_for(body.get("proof"))))


def api_ack(body: dict) -> dict:
    ok, msg = tracker.check_ack_number(body.get("ack") or "")
    return {"ok": ok, "message": msg}


# ---------- the case (step 7) ----------

def case_view(case: CaseFile) -> dict:
    today = now().date()
    txn_dt = datetime.strptime(case.record.txn_datetime.value, "%Y-%m-%d %H:%M")
    bank = case.record.bank.value
    bank_s = demo.BANK_SHORT.get(bank, bank)
    amount = int(case.record.amount_inr.value)
    utr = case.record.utr.value if case.record.utr else ""
    reported = case.bank_reported_on
    deadlines = tracker.compute_deadlines(txn_dt.date(), reported or today)
    rows = []
    for key, due in deadlines.items():
        left = tracker.days_left(due, today)
        if key in ("report_to_bank_and_ncrp", "report_to_bank"):
            title = f"Report to {bank_s}"
            sub = "5-day window" if key == "report_to_bank_and_ncrp" else "3 working days"
            if reported:
                rows.append({"title": title, "sub": f"Done on {reported:%d %b}", "right": "Done", "tone": "done"})
                continue
        else:
            title = f"{bank_s} must resolve"
            sub = "45 days" + ("" if reported else " · if you report today")
        if case.status == "closed":
            tone, right = "done", "Closed"
        elif left < 0:
            tone, right = "urgent", f"Passed {due:%d %b}"
        elif left == 0:
            tone, right = "urgent", "Today"
        else:
            tone = tracker.tone_for(left) if key != "bank_resolution" else ("check" if left <= 7 else "done")
            right = f"{left} day{'s' if left != 1 else ''} left" if left <= 7 else f"by {due:%d %b}"
        rows.append({"title": title, "sub": sub, "right": right, "tone": tone, "due": due.isoformat()})
    if case.ack_number:
        rows.append({"title": "Track complaint", "sub": "on cybercrime.gov.in",
                     "right": f"Ack {case.ack_number[:4]}…", "tone": "done"})
    else:
        rows.append({"title": "Report on 1930 or cybercrime.gov.in", "sub": "not reported yet",
                     "right": "Do it now", "tone": "urgent"})

    esc_from = tracker.escalation_from(reported or txn_dt.date(), txn_dt.date())
    regime = case.triage.regime
    if regime == "from_2027":
        rules_line = "Rules: RBI/2026-27/167, from 1 Jan 2027 · MHA SOP, 2 Jan 2026 (restoration) · checked 19 Dec 2026"
        regime_note = ""
    else:
        rules_line = "Rules: RBI circular 2017 (payments before 1 Jan 2027) · MHA SOP, 2 Jan 2026 (restoration) · checked 19 Dec 2026"
        regime_note = ("This payment was before 1 Jan 2027, so the RBI 5-day and 45-day rules don't apply. "
                       "Report to your bank as soon as possible.")
    urgent = any(r["tone"] == "urgent" for r in rows)
    if case.status == "closed":
        pill = ("done", "Closed · money returned")
    elif case.status == "escalation":
        pill = ("act", f"Escalating · {bank_s} refused")
    elif urgent:
        pill = ("act", f"Act today · report to {bank_s}")
    else:
        pill = ("check", f"In progress · waiting for {bank_s}")
    name = case.victim.get("name", "")
    escalation_ready = case.status == "escalation" or today >= esc_from
    return {
        "case_id": case.case_id,
        "status": case.status,
        "pill": {"tone": pill[0], "text": pill[1]},
        "ack": case.ack_number or "",
        "attachments": [a.model_dump() for a in case.attachments],
        "ack_kind": tracker.check_ack_number(case.ack_number or "")[1],
        "summary": {
            "Amount": f"₹{prechecks.fmt_inr(amount)}",
            "Date & time": f"{txn_dt.day} {txn_dt:%b %Y}, {demo.clock(txn_dt)}",
            "Bank": bank,
            "UTR": utr or "Not yet known",
            "Paid to": case.record.payee_handle.value if case.record.payee_handle else "Not known",
            "Scam type": case.triage.scam_type,
            "Urgency": {"high": "Urgent", "medium": "Act soon", "low": "Follow up"}[case.triage.urgency],
        },
        "deadlines": rows,
        "rules_line": rules_line,
        "regime_note": regime_note,
        "restoration_note": tracker.restoration_note(amount),
        "next_check": tracker.next_check(today).isoformat(),
        "next_check_label": f"{tracker.next_check(today):%a, %d %b}",
        "escalation_from": esc_from.isoformat(),
        "escalation_from_label": f"{esc_from:%d %b}",
        "bank_short": bank_s,
        "bank_reported_on": reported.isoformat() if reported else None,
        "letters": {
            "restoration": {
                "text": demo.restoration_claim(name, amount, utr, bank, case.ack_number, today, channel=case.payment_method),
                "rule": "Rule: MHA SOP, 2 Jan 2026, Para 11 · below ₹50,000 without an FIR, no court order",
                "ready": True,
            },
            "escalation": {
                "text": demo.escalation_letter(name, amount, utr, bank, case.ack_number, reported or txn_dt.date(), txn_dt.date(),
                                               channel=case.payment_method),
                "rule": ("Rule: RBI Ombudsman Scheme 2026 · 45 days without a reply for fraud from 1 Jan 2027"
                         if regime == "from_2027" else "Rule: RBI Ombudsman Scheme 2026 · 30 days without a reply"),
                "ready": escalation_ready,
            },
        },
        "drafts": {"ncrp_fields": case.drafts.ncrp_fields, "bank_letter": case.drafts.bank_letter},
        "history": case.history,
        "officer_notes": case.officer_notes or "",
        "today": today.isoformat(),
    }


def officer_notes(body: dict) -> str:
    """What the 1930 officer said (call companion), masked before it is saved: account numbers by demo.mask
    (#47) and, here only, phone numbers too (8-11 digits, #50). Amounts, the UTR and ack number stay whole."""
    notes = demo.mask((body.get("officer_notes") or "").strip())
    return re.sub(r"(?<!\w)\d{8,11}(?!\d)",
                  lambda m: m[0] if demo.is_money(notes, m.start(), m.end()) else "XXXX" + m[0][-4:], notes)


def api_create_case(body: dict, user: dict | None = None, token: str | None = None) -> dict:
    require(validation.step1(body.get("start") or {}), 1)
    about, details, dt, amount = confirmed(body)
    require(validation.step5(body.get("ack") or "", body.get("officer_notes") or ""), 5)
    ack = re.sub(r"\s", "", body.get("ack") or "") or None
    notes = officer_notes(body)
    attachments = attachments_from(body, user, token)
    require(validation.step6(body.get("reviewed") or {}), 6)
    built = build_drafts(about, details, dt, amount, ack, source_for(body.get("proof")))
    if not built["passed"]:
        raise ApiError(422, "The documents did not pass the final check.", {"drafts": "; ".join(built["problems"])})
    stamp = f"{now():%d %b %Y %H:%M}"
    case = CaseFile(
        case_id=tracker.new_case_id(now()),
        record=built["record"],
        triage=demo.triage(about["scam_type"], about.get("coerced") == "yes", dt, now()),
        drafts=built["pack"],
        ack_number=ack,
        attachments=attachments,
        reported_at=now(),
        deadlines=tracker.compute_deadlines(dt.date()),
        status="reported",
        history=[f"{stamp} · Confirmed the details with PaiseBodyguard",
                 f"{stamp} · Confirmed the payment details"]
                + ([f"{stamp} · Added the acknowledgement number {ack}"] if ack else [])
                + ([f"{stamp} · Noted what the officer told you to do"] if notes else [])
                + [f"{stamp} · Read the NCRP fields and the bank letter"],
        victim={k: (about.get(k) or "").strip() for k in ("name", "phone") if (about.get(k) or "").strip()},
        officer_notes=notes or None,
        payment_method=built["channel"],
    )
    if user and token and supabase_store.configured():
        try:
            supabase_store.save_case(case, user, token)
        except supabase_store.SupabaseError as e:
            raise ApiError(502, str(e))
    else:
        tracker.save_case(case)
    return case_view(case)


def get_case(case_id: str, user: dict | None = None, token: str | None = None) -> CaseFile:
    if user and token and supabase_store.configured():
        try:
            case = supabase_store.load_case(case_id, user, token)
        except supabase_store.SupabaseError as e:
            raise ApiError(502, str(e))
    else:
        case = tracker.load_case(case_id)
    if case is None:
        raise ApiError(404, "No saved case with that ID.")
    return case


def api_update_case(case_id: str, body: dict, user: dict | None = None, token: str | None = None) -> dict:
    case = get_case(case_id, user, token)
    stamp = f"{now():%d %b %Y %H:%M}"
    outcome = body.get("outcome")
    if outcome not in ("returned", "refused", "waiting", "reported_to_bank", "reported_official"):
        raise ApiError(422, "Choose what happened.", {"outcome": "Choose what happened."})
    ref = (body.get("bank_reference") or "").strip()[:60]
    if ref:
        case.bank_reference = ref
    if outcome == "reported_to_bank":
        try:
            on = date.fromisoformat(body.get("bank_reported_on") or "")
        except ValueError:
            raise ApiError(422, "Pick the date.", {"bank_reported_on": "Pick the date you reported to the bank."})
        if on > now().date():
            raise ApiError(422, "That date is after today.", {"bank_reported_on": "That date is after today."})
        case.bank_reported_on = on
        case.status = "bank_reported"
        txn_day = datetime.strptime(case.record.txn_datetime.value, "%Y-%m-%d %H:%M").date()
        case.deadlines = tracker.compute_deadlines(txn_day, on)
        case.history.append(f"{stamp} · Reported to the bank on {on:%d %b %Y}" + (f" (ref {ref})" if ref else ""))
    elif outcome == "reported_official":
        ack = re.sub(r"\s", "", body.get("ack") or "")
        errors = validation.step5(ack, body.get("officer_notes") or "")
        if not ack:  # optional on step 5, but this update is "I reported it"
            errors["ack"] = tracker.check_ack_number(ack)[1]
        if errors:
            raise ApiError(422, next(iter(errors.values())), errors)
        case.ack_number = ack
        case.status = "reported"
        case.history.append(f"{stamp} · Reported to 1930 / cybercrime.gov.in, acknowledgement {ack}")
        notes = officer_notes(body)
        if notes:
            case.officer_notes = f"{case.officer_notes}\n{notes}" if case.officer_notes else notes
            case.history.append(f"{stamp} · Noted what the officer told you to do")
    elif outcome == "returned":
        case.status = "closed"
        case.history.append(f"{stamp} · Money returned, case closed")
    elif outcome == "refused":
        case.status = "escalation"
        case.history.append(f"{stamp} · Bank refused; escalation letter drafted for approval")
    else:
        case.history.append(f"{stamp} · No reply yet, keep waiting")
    if user and token and supabase_store.configured():
        try:
            supabase_store.save_case(case, user, token)
        except supabase_store.SupabaseError as e:
            raise ApiError(502, str(e))
    else:
        tracker.save_case(case)
    return case_view(case)


def api_config() -> dict:
    samples = []
    n = now()
    for name, s in demo.all_samples(n.date()).items():
        rec = demo.read_sms(s["sms"], s["bank"])
        amt = int(rec.amount_inr.value) if rec.amount_inr else 0
        samples.append({"id": name, "label": name, "hard": name in demo.HARD_CASES,
                        "meta": f"₹{prechecks.fmt_inr(amt)} · {demo.BANK_SHORT.get(s['bank'], s['bank'])}",
                        "sms": s["sms"]})
    return {"today": n.isoformat(timespec="minutes"), "today_label": f"{n.day} {n:%b %Y}",
            "better_voice": sarvam.enabled(),
            "ai": llm.provider(),  # "gemini" (a key set on the host), "local", or None: code stand-ins
            # per agent: AI on or off, and whether it has its own key; never a key (ADR 025)
            "ai_agents": {a: {"on": llm.available(a), "key": llm.key_source(a)} for a in llm.AGENTS},
            "ai_checker_shares_drafter_key": llm.checker_shares_drafter_key(),
            "ai_model": llm.model_name(agent="rag") if llm.provider() == "gemini" else None,  # a name, never a key
            "scam_types": demo.SCAM_TYPES, "banks": demo.BANKS, "samples": samples,
            "rules": json.loads(tracker.RULEBOOK.read_text(encoding="utf-8"))["rules"]}


# Questions to the assistant (#109): each can be one Gemini call, so a client gets 20 a minute, all 600 an hour.
ASK_LIMITER = voice.RateLimiter(per_client=20, per_client_window=60, total=600, total_window=3600)


# ---------- HTTP plumbing ----------

STATIC_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
                ".ico": "image/x-icon",
                ".webp": "image/webp", ".mp4": "video/mp4", ".webm": "video/webm", ".pdf": "application/pdf",
                ".jpg": "image/jpeg", ".json": "application/json"}


class Handler(BaseHTTPRequestHandler):
    server_version = "GoldenHour/1.0"

    def log_message(self, fmt, *args):  # quieter console
        sys.stderr.write("  %s %s\n" % (self.command, self.path))

    def send_json(self, status: int, data: dict) -> None:
        raw = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        agents_used = llm.trace_header()
        if agents_used:  # which agents used the AI for this request (names only), for Inspect → Network → Headers
            self.send_header("X-Agents", agents_used)
        tokens = llm.tokens_header()
        if tokens:  # Gemini's token counts for this request, per agent (input+output), never any text
            self.send_header("X-Tokens", tokens)
        self.end_headers()
        self.wfile.write(raw)

    def body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ApiError(413, "That is too large.")
        if not length:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "Bad request.")
        if not isinstance(data, dict):
            raise ApiError(400, "Bad request.")
        return data

    def route(self, method: str) -> None:
        llm.start_trace()
        path = self.path.split("?", 1)[0]
        self.user = None
        self.token = None
        if path.startswith("/api/") and supabase_store.configured() and (path == "/api/upload" or path == "/api/case" or path.startswith("/api/case/")):
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return self.send_json(401, {"error": "Please sign in to save a case or upload evidence."})
            self.token = auth[7:].strip()
            try:
                self.user = supabase_store.authenticate(self.token)
            except supabase_store.SupabaseError as e:
                return self.send_json(401, {"error": str(e)})
        elif path == "/api/study" and supabase_store.configured():
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                self.token = auth[7:].strip()
                try:
                    self.user = supabase_store.authenticate(self.token)
                except supabase_store.SupabaseError:
                    self.user, self.token = None, None
        try:
            if path.startswith("/api/"):
                m = re.fullmatch(r"/api/case/([A-Za-z0-9-]{1,40})(/update)?", path)
                if method == "GET" and path == "/api/config":
                    return self.send_json(200, api_config())
                if method == "POST" and path == "/api/read":
                    return self.send_json(200, api_read(self.body()))
                if method == "POST" and path == "/api/drafts":
                    return self.send_json(200, api_drafts(self.body()))
                if method == "GET" and path == "/api/voice/loader.js":
                    raw = voice.loader_js().encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/javascript; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                if method == "GET" and path == "/api/voice/status":
                    return self.send_json(200, voice.local_status() if voice.provider() == "local" else voice.status())
                if method == "POST" and path in ("/api/voice/local/heartbeat", "/api/voice/local/hangup"):
                    call_id = str(self.body().get("call_id", ""))[:80]
                    if path.endswith("heartbeat"):
                        return self.send_json(200, {"ok": voice.local_heartbeat(call_id)})
                    voice.local_hangup(call_id)
                    return self.send_json(200, {"ok": True})
                if method == "POST" and path == "/api/voice/local/session":
                    ctx = self.body().get("context", "app")
                    return self.send_json(200, {"session": voice.local_session(ctx if ctx in voice.CONTEXTS else "app"),
                                                "ws_url": voice.local_ws_url()})
                if method == "POST" and path == "/api/voice/local/calls":
                    if voice.provider() != "local":
                        raise ApiError(404, "Not found.")
                    if not voice.LIMITER.allow(self.client_address[0]):
                        raise ApiError(429, "Too many voice sessions started. Please wait a minute.")
                    if "application/sdp" not in (self.headers.get("Content-Type") or ""):
                        raise ApiError(415, "Expected application/sdp.")
                    length = int(self.headers.get("Content-Length") or 0)
                    if not 0 < length <= 200_000:
                        raise ApiError(400, "Bad request.")
                    try:
                        answer, call_id = voice.local_call(self.rfile.read(length).decode("utf-8", "replace"))
                        answer = answer.encode("utf-8")
                    except voice.VoiceError as e:
                        raise ApiError(e.status, e.message)
                    self.send_response(201)
                    self.send_header("X-Call-Id", call_id)
                    self.send_header("Content-Type", "application/sdp")
                    self.send_header("Content-Length", str(len(answer)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(answer)
                    return
                if method == "POST" and path == "/api/voice/session":
                    if not voice.LIMITER.allow(self.client_address[0]):
                        raise ApiError(429, "Too many voice sessions started. Please wait a minute.")
                    try:
                        ctx = self.body().get("context", "app")
                        return self.send_json(200, voice.mint_client_secret(context=ctx if ctx in voice.CONTEXTS else "app"))
                    except voice.VoiceError as e:
                        raise ApiError(e.status, e.message)
                if method == "POST" and path == "/api/intake":
                    body = self.body()
                    msgs = body.get("messages") or []
                    if not isinstance(msgs, list) or len(msgs) > 120 or not all(isinstance(m, dict) for m in msgs):
                        raise ApiError(400, "Bad request.")
                    reply = coordinator.intake_turn(msgs, body.get("lang") or "en", now())
                    return self.send_json(200, {**reply, "say": sarvam.signatures(reply)})
                if method == "POST" and path in ("/api/speech/hear", "/api/speech/say") and sarvam.enabled():
                    if not sarvam.LIMITER.allow(self.client_address[0]):
                        raise ApiError(429, "Too many voice requests. Please wait a minute.")
                    try:
                        if path.endswith("say"):
                            body = self.body()
                            return self.send_json(200, {"audio": sarvam.say(str(body.get("text") or ""), str(body.get("lang") or ""), str(body.get("sig") or ""))})
                        length = int(self.headers.get("Content-Length") or 0)
                        if length > sarvam.MAX_AUDIO:
                            raise ApiError(413, "That recording is too long.")
                        lang = "hi" if "lang=hi" in self.path else "en"
                        return self.send_json(200, {"text": sarvam.hear(self.rfile.read(max(0, length)), self.headers.get("Content-Type") or "", lang)})
                    except voice.VoiceError as e:
                        raise ApiError(e.status, e.message)
                if method == "POST" and path == "/api/ask":
                    if not ASK_LIMITER.allow(self.client_address[0]):
                        raise ApiError(429, "Too many questions. Please wait a minute.")
                    body = self.body()
                    question, case = body.get("question"), body.get("case")
                    if not isinstance(question, str) or not question.strip() or len(question) > 500 or \
                            (case is not None and not isinstance(case, dict)):
                        raise ApiError(400, "Please type a question (up to 500 characters).")
                    return self.send_json(200, coordinator.ask(question, body.get("lang") or "en", case))
                if method == "POST" and path == "/api/intake/review":
                    body = self.body()
                    return self.send_json(200, coordinator.review_summary(body.get("values") or {}, body.get("lang") or "en", now()))
                if method == "POST" and path == "/api/advice":
                    body = self.body()
                    return self.send_json(200, coordinator.advice(body.get("about") or {}, body.get("lang") or "en", now()))
                if method == "POST" and path == "/api/upload":
                    return self.send_json(200, api_upload(self.body(), self.user, self.token))
                if method == "POST" and path == "/api/study":
                    run = study.StudyRun.model_validate(self.body())
                    if supabase_store.configured():
                        supabase_store.record_study(run, self.user, self.token)
                    else:
                        study.record(run)
                    return self.send_json(200, {"saved": True})
                if method == "POST" and path == "/api/ack":
                    return self.send_json(200, api_ack(self.body()))
                if method == "POST" and path == "/api/case":
                    return self.send_json(200, api_create_case(self.body(), self.user, self.token))
                if m and method == "GET" and not m.group(2):
                    return self.send_json(200, case_view(get_case(m.group(1), self.user, self.token)))
                if m and method == "POST" and m.group(2):
                    return self.send_json(200, api_update_case(m.group(1), self.body(), self.user, self.token))
                if m and method == "DELETE" and not m.group(2):
                    get_case(m.group(1), self.user, self.token)
                    if self.user and self.token and supabase_store.configured():
                        try:
                            supabase_store.delete_case(m.group(1), self.user, self.token)
                        except supabase_store.SupabaseError as e:
                            raise ApiError(502, str(e))
                    else:
                        tracker.delete_case(m.group(1))
                    return self.send_json(200, {"deleted": True})
                raise ApiError(404, "Not found.")
            if method != "GET":
                raise ApiError(405, "Method not allowed.")
            self.serve_static(path)
        except ApiError as e:
            self.send_json(e.status, {"error": e.message, "errors": e.errors})
        except supabase_store.SupabaseError as e:
            self.send_json(502, {"error": str(e)})
        except (ValidationError, KeyError, ValueError, TypeError) as e:
            self.log_message("bad request: %s", str(e)[:300])  # details stay in the server log
            self.send_json(400, {"error": "Something in the request was not right."})

    def serve_static(self, path: str) -> None:
        # One website: the showcase (site/) at /, the working app (web/) at /app/. /booth/ is an old address.
        if path in ("/booth", "/app"):
            self.send_response(301)
            self.send_header("Location", path + "/")
            self.end_headers()
            return
        if path.startswith("/app/"):
            rel = path[len("/app/"):] or "index.html"
            target = (WEB / rel).resolve()
            if WEB not in target.parents or not target.is_file():
                target = WEB / "index.html"  # single-page app
        else:
            rel = path[len("/booth/"):] if path.startswith("/booth/") else path.lstrip("/")
            rel = rel or "index.html"
            target = (SITE / rel).resolve()
            if SITE not in target.parents or not target.is_file():
                target = (WEB / rel).resolve()  # the app's own files (/app.js, /styles.css, /voice.js …)
                if WEB not in target.parents or not target.is_file():
                    raise ApiError(404, "Not found.")
        raw = target.read_bytes()
        rng = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if rng and (rng.group(1) or rng.group(2)):  # Safari needs ranges to play video
            size = len(raw)
            if rng.group(1):
                start, end = int(rng.group(1)), int(rng.group(2) or size - 1)
            else:
                start, end = max(0, size - int(rng.group(2))), size - 1
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            raw = raw[start:end + 1]
        else:
            self.send_response(200)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", STATIC_TYPES.get(target.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_DELETE(self):
        self.route("DELETE")


def make_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Golden Hour Assistant (local demo)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    httpd = make_server(args.host, args.port)
    print(f"\n  Golden Hour Assistant is running.\n  App          http://localhost:{args.port}\n"
          f"  Booth site   http://localhost:{args.port}/booth/\n"
          f"  Voice        {voice.provider_summary()}\n"
          f"  Date in India: {now():%d %b %Y, %H:%M} · press Ctrl+C to stop.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")


def running_in_streamlit() -> bool:
    """True when Streamlit is executing this file (e.g. Streamlit Cloud with server.py as the main file)."""
    if "streamlit" not in sys.modules:
        return False
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


if __name__ == "__main__":
    if running_in_streamlit():
        # Streamlit can't host this HTTP server (it already owns the port, issue #61): show the Streamlit app instead.
        import runpy
        runpy.run_path(str(Path(__file__).resolve().parent / "app.py"), run_name="__main__")
    else:
        main()
