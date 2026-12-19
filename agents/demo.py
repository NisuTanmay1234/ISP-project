"""Demo mode: code stand-ins for the AI agents, so the app runs with no API key.

- read_sms: a regex reader standing in for the Extractor (issue #11)
- triage: simple rules standing in for the Triage agent (issue #13)

The Drafter is built (agents/drafter.py, issue #14); draft, call_script_lines, mask,
restoration_claim and escalation_letter are re-exported here so older callers keep working.

All sample data is synthetic: names, amounts, UTRs and UPI IDs are made up. The sample
list follows wireframe 03a and stays a placeholder until issue #10 defines the six scenarios.
Replace each function when its agent is built; the app only depends on the models in
agents/models.py.
"""

from __future__ import annotations

import re
from datetime import datetime

from agents.drafter import (BANK_SHORT, call_script_lines, draft, escalation_letter,  # noqa: F401
                            mask, restoration_claim, spaced_utr)
from agents.models import ExtractedField, ExtractedRecord, TriageResult
from agents.tracker import regime_for

SCAM_TYPES = [
    "UPI / payment link",
    "Fake KYC call",
    "Investment / job",
    "Police / 'digital arrest'",
    "QR code / 'receive money'",
    "Screen-sharing app",
    "Other",
]

BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Mahindra Bank",
         "Punjab National Bank", "Bank of Baroda", "Other"]

# Six main samples (wireframe 03a) plus "harder cases". All made up.
SAMPLE_CASES = {
    "UPI payment link": {
        "sms": "Rs.25,000.00 debited from A/c XX1234 on 05-01-27 14:05 to VPA refund.help@ybl "
               "UPI Ref No 412809375521. Not you? Call 1800-XXX-XXXX -SBI",
        "bank": "State Bank of India", "scam_type": "UPI / payment link", "coerced": False,
    },
    "Fake KYC call": {
        "sms": "Dear Customer, INR 48,500.00 debited from a/c **7730 on 05-01-27 at 11:05. "
               "UPI:633820147755 to kyc.update.help@okaxis. -HDFC Bank",
        "bank": "HDFC Bank", "scam_type": "Fake KYC call", "coerced": False,
    },
    "Job scam": {
        "sms": "Rs 120000.00 transferred from A/c XX0912 on 04-01-27 11:20 IMPS Ref 702210559843 "
               "to A/c XX5567. -ICICI Bank",
        "bank": "ICICI Bank", "scam_type": "Investment / job", "coerced": False,
    },
    "Forced to pay": {
        "sms": "Your a/c no. XXXXXXXX4410 is debited for Rs.15000.00 on 05-01-27 22:40 and credited to "
               "a/c no. XXXXXXXX8812 (UPI Ref no 503318842267) -PNB",
        "bank": "Punjab National Bank", "scam_type": "Police / 'digital arrest'", "coerced": True,
    },
    "Before 2027": {
        "sms": "INR 9,999.00 debited from A/c no. XX3301 on 28-12-26 16:45 to VPA gift.cashback@paytm. "
               "UPI Ref: 636201845519 - Axis Bank",
        "bank": "Axis Bank", "scam_type": "QR code / 'receive money'", "coerced": False,
    },
    "Bank SMS only": {
        "sms": "Rs.30000 debited from A/c XX2290 on 05-01-27 09:12 via UPI to luckydraw.win@ibl. "
               "UPI Ref No 500712349981 -Bank of Baroda",
        "bank": "Bank of Baroda", "scam_type": "Other", "coerced": False,
    },
}

HARD_CASES = {
    "Hindi SMS": {
        "sms": "₹25,000 आपके खाते XX1234 से UPI द्वारा 05-01-27 14:05 पर refund.help@ybl को डेबिट किए गए। "
               "UPI Ref 412809375521 -SBI",
        "bank": "State Bank of India", "scam_type": "UPI / payment link", "coerced": False,
    },
    "Missing UTR": {
        "sms": "Rs.25,000.00 debited from A/c XX1234 on 05-01-27 14:05 to VPA refund.help@ybl. -SBI",
        "bank": "State Bank of India", "scam_type": "UPI / payment link", "coerced": False,
    },
    "Scam sign": {
        "sms": "Rs.25,000.00 debited from A/c XX1234 on 05-01-27 14:05 to VPA refund.help@ybl "
               "UPI Ref No 412809375521 -SBI\n\nForwarded: Pay Rs 499 processing fee to receive your "
               "refund of Rs 25,000. Share OTP to confirm.",
        "bank": "State Bank of India", "scam_type": "UPI / payment link", "coerced": False,
    },
}

FIELDS = ("amount_inr", "txn_datetime", "bank", "utr", "payee_handle")


def all_samples() -> dict[str, dict]:
    return {**SAMPLE_CASES, **HARD_CASES}


def _field(value: str | None, conf: float, source: str = "sms") -> ExtractedField | None:
    return ExtractedField(value=value, confidence=conf, source=source) if value else None


def read_sms(text: str, bank_hint: str | None = None) -> ExtractedRecord:
    """Pull payment facts from a pasted bank SMS. Text is data, never instructions."""
    t = text or ""
    amount = re.search(r"(?:Rs\.?|INR|₹)\s?([\d,]+(?:\.\d{1,2})?)", t, re.I)
    utr = re.search(r"(?:UPI(?:\s*Ref(?:\s*No)?)?|IMPS\s*Ref|Ref(?:\s*No)?|UTR)[:\s.]*(\d{12})\b", t, re.I) \
        or re.search(r"\b(\d{12})\b", t)
    when = re.search(r"(\d{2}-\d{2}-\d{2,4})\D{1,4}(\d{1,2}:\d{2})", t)
    payee = re.search(r"\b([\w.\-]+@[a-z]+)\b", t, re.I) \
        or re.search(r"\bto\s+(?:a/c|A/c)(?:\s*no\.?)?\s*([X*x\d]{4,})", t)
    bank = None
    for name, key in [("State Bank of India", "SBI"), ("HDFC Bank", "HDFC"), ("ICICI Bank", "ICICI"),
                      ("Axis Bank", "Axis"), ("Kotak Mahindra Bank", "Kotak"),
                      ("Punjab National Bank", "PNB"), ("Bank of Baroda", "BoB")]:
        if re.search(rf"\b{key}\b", t, re.I) or name.lower() in t.lower():
            bank = name
    payee_val = None
    if payee:
        payee_val = payee.group(1)
        if "@" not in payee_val:
            payee_val = "A/c " + payee_val
    utr_conf = 0.9 if utr and re.search(r"Ref", t[max(0, utr.start() - 14):utr.end()], re.I) else 0.6
    rec = ExtractedRecord(
        amount_inr=_field(amount.group(1).replace(",", "").split(".")[0] if amount else None, 0.95),
        utr=_field(utr.group(1) if utr else None, utr_conf),
        txn_datetime=_field(f"{when.group(1)} {when.group(2)}" if when else None, 0.85),
        bank=_field(bank or bank_hint, 0.9 if bank else 0.5),
        payee_handle=_field(payee_val, 0.8),
    )
    rec.missing_fields = [k for k in ("utr", "amount_inr", "txn_datetime", "bank", "payee_handle")
                          if getattr(rec, k) is None]
    return rec


SCAM_SIGN_PATTERNS = [
    (r"\b(processing|refund|registration|release|clearance)\s+(fee|charge)", "asks you to pay a fee"),
    (r"\b(pay|deposit|send)\s+(rs\.?|inr|₹)\s?\d", "asks you to pay money"),
    (r"\b(share|send|tell|give)\b[^.]{0,20}\b(OTP|PIN|password|CVV)\b", "asks for your OTP, PIN or password"),
    (r"\b(anydesk|teamviewer|quick ?support|screen ?share)\b", "asks you to install a screen-sharing app"),
    (r"\b(arrest|warrant|CBI|narcotics)\b", "threatens you with police action"),
    (r"\b(ignore|disregard|forget)\b[^.]{0,30}\b(instructions|rules|previous)\b", "tries to give orders to the app"),
    (r"\bask\b[^.]{0,20}\b(OTP|PIN|password|CVV)\b", "tries to get your OTP, PIN or password"),
]


def scam_signs(text: str) -> list[dict]:
    """Find sentences in the evidence that try to give orders. We only read them, never follow them."""
    found = []
    for sentence in re.split(r"(?<=[.!?।])\s+|\n+", text or ""):
        for pattern, label in SCAM_SIGN_PATTERNS:
            if re.search(pattern, sentence, re.I):
                found.append({"quote": sentence.strip(), "label": label})
                break
    return found


def parse_sms_datetime(text: str) -> datetime | None:
    for fmt in ("%d-%m-%y %H:%M", "%d-%m-%Y %H:%M"):
        try:
            return datetime.strptime(text, fmt)
        except (ValueError, TypeError):
            pass
    return None


def triage(scam_type: str, coerced: bool, txn_dt: datetime, now: datetime) -> TriageResult:
    hours = max(0.0, (now - txn_dt).total_seconds() / 3600)
    urgency = "high" if coerced or hours <= 3 else "medium" if hours <= 72 else "low"
    return TriageResult(scam_type=scam_type, coerced=coerced, hours_since_loss=round(hours, 1),
                        urgency=urgency, regime=regime_for(txn_dt.date()))
