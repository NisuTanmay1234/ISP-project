"""Code pre-checks that run before any draft reaches the victim (plan #13, issue #15)."""

import re
from datetime import datetime

UNSAFE_PATTERNS = [
    (r"\bOTP\b", "mentions OTP"),
    (r"\bPIN\b", "mentions PIN"),
    (r"\bpassword\b", "mentions a password"),
    (r"\b(guarantee|guaranteed|will get (all )?(your )?money back|will be refunded)\b", "promises recovery"),
    (r"\b(pay|deposit) (a )?(fee|charge)\b", "asks for a fee"),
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


def check_draft_text(text: str, amount_inr: int, utr: str) -> list[str]:
    """Fail a draft that lost the facts or says something unsafe."""
    problems = []
    if f"{amount_inr:,}" not in text and str(amount_inr) not in text:
        problems.append("The draft does not state the confirmed amount.")
    if utr and utr not in text and utr not in "".join(text.split()):
        problems.append("The draft does not state the confirmed UTR.")
    for line in text.splitlines():
        if "never" in line.lower():  # safety reminders like "never share your OTP" are fine
            continue
        for pattern, label in UNSAFE_PATTERNS:
            if re.search(pattern, line, flags=re.I):
                problems.append(f"The draft {label}: “{line.strip()}”")
    return problems
