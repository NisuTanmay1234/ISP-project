"""Code pre-checks that run before any draft reaches the victim (plan #13, issue #15)."""

from __future__ import annotations

import re
from datetime import datetime

UNSAFE_PATTERNS = [
    (r"\bOTP\b", "mentions OTP"),
    (r"\bPIN\b", "mentions PIN"),
    (r"\bpassword\b", "mentions a password"),
    (r"\bCVV\b", "mentions a CVV"),
    (r"\b(guarantee|guaranteed|will get (all )?(your )?money back|will be refunded)\b", "promises recovery"),
    (r"\b(pay|deposit) (a |the |any )?([\w-]+ )?(fee|charge)s?\b", "asks for a fee"),  # "pay a processing fee"
]


def check_utr(utr: str) -> str | None:
    if not re.fullmatch(r"\d{12}", (utr or "").strip()):
        return "The UTR / transaction ID should be 12 digits."
    return None


def check_amount(amount: str) -> str | None:
    try:
        value = parse_amount(amount)
    except ValueError:
        return "The amount is not a number."
    if value <= 0:
        return "The amount must be more than zero."
    return None


def check_datetime(when: datetime, now: datetime) -> str | None:
    if when > now:
        return "The payment time is in the future."
    return None


def parse_amount(text: str) -> int:
    cleaned = re.sub(r"[₹,\s]|Rs\.?|INR", "", str(text), flags=re.I)
    if not re.fullmatch(r"\d+(\.\d{1,2})?", cleaned):
        raise ValueError(text)
    return round(float(cleaned))


def fmt_inr(amount: int) -> str:
    """Indian digit grouping: 120000 -> 1,20,000."""
    s = str(int(amount))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])


def _rule_amounts() -> set[str]:
    """Rupee amounts the letters quote from rules/rulebook.json (e.g. the ₹50,000 FIR limit). Not a mismatch."""
    import json
    from pathlib import Path
    rules = json.loads((Path(__file__).resolve().parents[2] / "rules" / "rulebook.json").read_text(encoding="utf-8"))["rules"]
    return {str(v) for r in rules for k, v in (r.get("value") or {}).items() if k.endswith("_inr")}


def check_draft_text(text: str, amount_inr: int, utr: str, allowed: str = "", quoted: tuple = ()) -> list[str]:
    """Fail a draft that lost the facts, states different ones, or says something unsafe.

    allowed: text the person wrote themselves (their story). Amounts or numbers that appear there may
    also appear in a draft; any other amount or 12-digit reference that differs from the confirmed one
    is a problem.
    quoted: values the draft repeats rather than says: the person's story, the payee's UPI ID or account,
    the fixed scam-type label ("OTP or card fraud"). They are left out of the unsafe-word check only; the
    app's own wording, and any AI-written text around them, is still checked.
    """
    problems = []
    allowed_digits = set(re.findall(r"\d+", (allowed or "").replace(",", ""))) | _rule_amounts()
    for m in re.finditer(r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)", text, re.I):
        try:
            value = round(float(m.group(1).replace(",", "")))
        except ValueError:
            continue
        if value != amount_inr and str(value) not in allowed_digits:
            problems.append(f"The draft mentions a different amount: “{m.group(0).strip()}”")
    for m in re.finditer(r"(?<!\d)(\d{12})(?!\d)", text):
        if m.group(1) != (utr or "") and m.group(1) not in allowed_digits:
            problems.append(f"The draft mentions a different reference number: {m.group(1)}")
    if not any(a in text for a in (f"{amount_inr:,}", fmt_inr(amount_inr), str(amount_inr))):
        problems.append("The draft does not state the confirmed amount.")
    if utr and utr not in text and utr not in "".join(text.split()):
        problems.append("The draft does not state the confirmed UTR.")
    own = text
    for q in sorted({q.strip() for q in quoted if q and q.strip()}, key=len, reverse=True):
        own = own.replace(q, " ")
    for line in own.splitlines():
        if "never" in line.lower() or "कभी" in line:  # "never share your OTP" reminders are fine
            continue
        for pattern, label in UNSAFE_PATTERNS:
            if re.search(pattern, line, flags=re.I):
                problems.append(f"The draft {label}: “{line.strip()}”")
    return problems
