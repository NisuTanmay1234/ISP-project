"""Step gates: what each screen needs before the victim can go on.

The browser checks the same rules as you type, so the Continue button stays disabled;
the server runs these again, so a step cannot be skipped by calling the API directly.
Each function returns {field: message}; an empty dict means the step is complete.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from agents import demo, prechecks, tracker

WHEN_CHOICES = ("just_now", "1_2_hours", "today", "earlier")
COERCED_CHOICES = ("yes", "no", "not_sure")
METHOD_CHOICES = ("upi_app", "qr", "bank_transfer", "other")
# Step-4 rows the voice intake bot can fill in (ADR 014). Each one it fills is only a proposal.
INTAKE_KEYS = ("scam_type", "method", "coerced", "story", "amount", "datetime", "bank", "utr", "payee")


def step1(data: dict) -> dict[str, str]:
    return {} if data.get("called_1930") is True else {"called_1930": "Tick the box once you have called 1930."}


def step2(about: dict, today: date) -> dict[str, str]:
    errors = {}
    if about.get("scam_type") not in demo.SCAM_TYPES:
        errors["scam_type"] = "Choose what kind of scam it was."
    when = about.get("when")
    if when not in WHEN_CHOICES:
        errors["when"] = "Choose when the money left your account."
    elif when == "earlier":
        try:
            d = date.fromisoformat(about.get("when_date") or "")
            if d > today:
                errors["when_date"] = "This date is after today."
        except ValueError:
            errors["when_date"] = "Pick the date the money left."
    if about.get("coerced") not in COERCED_CHOICES:
        errors["coerced"] = "Tell us if you were threatened or forced to pay."
    if about.get("method") and about.get("method") not in METHOD_CHOICES:
        errors["method"] = "Choose how the money was sent."
    name = (about.get("name") or "").strip()
    if name and not re.fullmatch(r"[A-Za-z\u0900-\u097F .'-]{2,60}", name):
        errors["name"] = "Use letters only (2 to 60)."
    phone = re.sub(r"[\s-]", "", about.get("phone") or "")
    if phone and not re.fullmatch(r"(\+91)?[6-9]\d{9}", phone):
        errors["phone"] = "A 10-digit mobile number starting with 6, 7, 8 or 9."
    if len(about.get("story") or "") > 1000:
        errors["story"] = "Keep it under 1,000 characters."
    return errors


def intake_lists(intake: dict | None) -> tuple[set[str], set[str]]:
    """(proposed, confirmed) row names from the voice intake bot record; anything malformed is ignored."""
    intake = intake if isinstance(intake, dict) else {}

    def names(key: str) -> set[str]:
        value = intake.get(key)
        return {k for k in value if isinstance(k, str)} if isinstance(value, list) else set()

    return names("proposed"), names("confirmed")


def step3(proof: dict, intake: dict | None = None) -> dict[str, str]:
    kind = proof.get("kind")
    if kind == "sms" and (proof.get("text") or "").strip():
        return {}
    if kind == "image" and proof.get("has_image"):
        return {}
    if kind in ("manual", "sample"):
        return {}
    if kind == "intake":  # answered by talking to the intake bot: only counts if it proposed something
        proposed, _ = intake_lists(intake)
        if proposed and proposed <= set(INTAKE_KEYS):
            return {}
    return {"proof": "Upload a screenshot, paste the bank SMS, or choose to type the details."}


def parse_txn_datetime(text: str) -> datetime | None:
    try:
        return datetime.fromisoformat((text or "").strip())
    except ValueError:
        return None


def step4(details: dict, now: datetime, intake: dict | None = None) -> dict[str, str]:
    """The confirmed payment details. Every highlighted field must have been confirmed or fixed.

    `intake` is the voice intake bot's record (ADR 014): every row it proposed must also be in its
    `confirmed` list, which the browser fills only from the victim's own (trusted) clicks on step 4.
    """
    errors = {}
    proposed, confirmed = intake_lists(intake)
    if proposed - set(INTAKE_KEYS):
        errors["intake"] = "Unknown answers from the intake bot."
    elif proposed - confirmed:
        n = len(proposed - confirmed)
        errors["intake"] = f"Confirm {n} answer{'s' if n > 1 else ''} the intake bot filled in (yellow rows)."
    err = prechecks.check_amount(details.get("amount") or "")
    if err:
        errors["amount"] = err
    dt = parse_txn_datetime(details.get("datetime"))
    if dt is None:
        errors["datetime"] = "Enter the date and time of the payment."
    else:
        err = prechecks.check_datetime(dt, now)
        if err:
            errors["datetime"] = f"The date can't be after today ({now:%d %b %Y, %H:%M})."
        elif dt.year < 2020:
            errors["datetime"] = "Check the year."
    if not (details.get("bank") or "").strip():
        errors["bank"] = "Choose your bank."
    if not details.get("utr_missing"):
        err = prechecks.check_utr(re.sub(r"\s", "", details.get("utr") or ""))
        if err:
            n = len(re.sub(r"\D", "", details.get("utr") or ""))
            errors["utr"] = f"UTR must be 12 digits. This has {n}." if n else "Enter the 12-digit UTR, or say you don't have it yet."
    if not details.get("payee_unknown"):
        payee = (details.get("payee") or "").strip()
        if not payee:
            errors["payee"] = "Enter the UPI ID or account the money went to, or say you don't know."
        elif len(payee) > 80:
            errors["payee"] = "That is too long."
    last4 = (details.get("account_last4") or "").strip()
    if last4 and not re.fullmatch(r"\d{4}", last4):
        errors["account_last4"] = "Only the last 4 digits."
    unresolved = [f for f in details.get("unresolved") or []]
    if unresolved:
        errors["unresolved"] = f"Confirm {len(unresolved)} highlighted field(s)."
    return errors


def step5(ack: str) -> dict[str, str]:
    if not re.sub(r"\s", "", ack or ""):
        return {"ack": "Enter the 14-digit acknowledgement number from 1930."}
    ok, msg = tracker.check_ack_number(ack or "")
    return {} if ok else {"ack": msg}


def step6(reviewed: dict) -> dict[str, str]:
    errors = {}
    if not reviewed.get("ncrp_viewed"):
        errors["ncrp_viewed"] = "Open and read the NCRP complaint fields."
    if not reviewed.get("letter_viewed"):
        errors["letter_viewed"] = "Open and read the bank letter."
    if not reviewed.get("confirmed"):
        errors["confirmed"] = "Tick the box to say you have read both and they are correct."
    return errors
