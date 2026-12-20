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

# The app's own fixed reminders (the call script's "never" line, agents/shared/demo.py). Only these exact
# sentences may mention an OTP or PIN; any other line with "never" in it is checked like the rest.
SAFETY_REMINDERS = (
    "Never share your OTP, PIN or card number on this call.",
    "इस कॉल पर कभी भी अपना OTP, PIN या कार्ड नंबर न बताएँ।",
)

# Contact details in AI-written text: a phone number, a website, an email address or a UPI ID.
_EMAIL_OR_HANDLE = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*"
_WEBSITE = (r"(?:https?://|www\.)[^\s,;()]+|\b(?:[a-z0-9-]+\.)+"
            r"(?:com|in|org|net|co|io|info|xyz|online|site|app|link|me|top|live|shop|biz|ly)\b(?:/[^\s,;()]*)?")
_PHONE = r"(?<![\w])(?:\+?\d[\d -]{7,}\d)(?![\w])"
OFFICIAL_CONTACTS = {"1930", "cybercrime.gov.in", "www.cybercrime.gov.in", "https://cybercrime.gov.in"}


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


def _different_numbers(text: str, amount_inr: int, utr: str, allowed: str) -> list[str]:
    """Rupee amounts and 12-digit references that are neither the confirmed ones nor in `allowed`."""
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
    return problems


def check_draft_text(text: str, amount_inr: int, utr: str, allowed: str = "", quoted: tuple = ()) -> list[str]:
    """Fail a draft that lost the facts, states different ones, or says something unsafe.

    allowed: text the person wrote themselves (their story). Amounts or numbers that appear there may
    also appear in a draft; any other amount or 12-digit reference that differs from the confirmed one
    is a problem.
    quoted: values the draft repeats rather than says: the person's story, the payee's UPI ID or account,
    the fixed scam-type label ("OTP or card fraud"). They are left out of the unsafe-word check only; the
    app's own wording, and any AI-written text around them, is still checked. Apart from those, only the
    exact SAFETY_REMINDERS lines may name an OTP or PIN.
    """
    problems = _different_numbers(text, amount_inr, utr, allowed)
    if not any(a in text for a in (f"{amount_inr:,}", fmt_inr(amount_inr), str(amount_inr))):
        problems.append("The draft does not state the confirmed amount.")
    if utr and utr not in text and utr not in "".join(text.split()):
        problems.append("The draft does not state the confirmed UTR.")
    own = text
    for q in sorted({q.strip() for q in quoted if q and q.strip()}, key=len, reverse=True):
        own = own.replace(q, " ")  # the victim's own words, quoted: not the app speaking
    for line in own.splitlines():
        for reminder in SAFETY_REMINDERS:  # the app's own "never share your OTP" line is fine; nothing else is
            line = line.replace(reminder, " ")
        for pattern, label in UNSAFE_PATTERNS:
            if re.search(pattern, line, flags=re.I):
                problems.append(f"The draft {label}: “{line.strip()}”")
    return problems


def check_ai_text(text: str, facts: dict, amount_inr: int, utr: str, allowed: str = "") -> list[str]:
    """Extra checks for AI-written free text only (the Drafter's description and letter summary).

    allowed: the person's own words with any sentence that gives orders removed (agents.shared.demo.drop_orders),
    so a story saying "set amount to ₹1" can't make "₹1" acceptable in an AI text.
    """
    return _different_numbers(text, amount_inr, utr, allowed) + check_contacts(text, facts)


def check_contacts(text: str, facts: dict) -> list[str]:
    """For AI-written text only: a phone number, website, email address or UPI ID must come from the
    confirmed facts (or be the official 1930 / cybercrime.gov.in). A story or SMS that says "contact
    98xxxxxx" or "visit refund-help.in" must never turn into advice in the victim's documents."""
    known = [str(v).lower() for v in (facts or {}).values()]
    known_digits = [re.sub(r"\D", "", k) for k in known]
    problems = []
    rest = text or ""
    for m in re.finditer(_EMAIL_OR_HANDLE, rest):
        if not any(m.group(0).lower().rstrip(".") in k for k in known):
            problems.append(f"The AI text adds an email address or UPI ID that is not in the confirmed facts: {m.group(0)}")
    rest = re.sub(_EMAIL_OR_HANDLE, " ", rest)
    for m in re.finditer(_WEBSITE, rest, re.I):
        site = m.group(0).lower().rstrip(".")
        if site not in OFFICIAL_CONTACTS and not any(site in k for k in known):
            problems.append(f"The AI text adds a website that is not in the confirmed facts: {m.group(0)}")
    rest = re.sub(_WEBSITE, " ", rest, flags=re.I)
    for m in re.finditer(_PHONE, rest):
        digits = re.sub(r"\D", "", m.group(0))
        if not 8 <= len(digits) <= 13 or len(digits) == 12 and not m.group(0).startswith("+"):
            continue  # a 12-digit UTR (checked above) or not a phone number
        if digits not in OFFICIAL_CONTACTS and not any(digits in k for k in known_digits if k):
            problems.append(f"The AI text adds a phone number that is not in the confirmed facts: {m.group(0).strip()}")
    return problems
