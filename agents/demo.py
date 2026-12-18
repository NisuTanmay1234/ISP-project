"""Demo mode: code stand-ins for the AI agents, so the app runs with no API key.

- read_sms: a regex reader standing in for the Extractor (issue #11)
- triage: simple rules standing in for the Triage agent (issue #13)
- draft: fixed templates standing in for the Drafter (issue #14)

All sample data is synthetic. Replace each function when its agent is built;
the app only depends on the models in agents/models.py.
"""

import re
from datetime import datetime

from agents.models import DraftPack, ExtractedField, ExtractedRecord, TriageResult
from agents.tracker import regime_for

SAMPLE_CASES = {
    "Fake KYC link (₹45,000)": {
        "sms": "Rs.45,000.00 debited from A/c XX4821 on 05-01-27 14:32 to VPA kyc.update.help@okaxis "
               "UPI Ref No 701542883910. Not you? Call 1800-XXX-XXXX -SBI",
        "bank": "State Bank of India",
        "scam_type": "Fake KYC / account block link",
        "coerced": False,
    },
    "Fake buyer QR code (₹12,500)": {
        "sms": "Dear Customer, INR 12,500.00 debited from a/c **7730 on 28-12-26 at 19:05. "
               "UPI:633820147755 to quickpay.olx@ybl. -HDFC Bank",
        "bank": "HDFC Bank",
        "scam_type": "QR code / 'receive money' request",
        "coerced": False,
    },
    "Digital arrest call (₹2,10,000)": {
        "sms": "Rs 210000.00 transferred from A/c XX0912 on 03-01-27 11:20 IMPS Ref 702210559843 "
               "to A/c XX5567. -ICICI Bank",
        "bank": "ICICI Bank",
        "scam_type": "Impersonation of police / 'digital arrest'",
        "coerced": True,
    },
}

SCAM_TYPES = [
    "Fake KYC / account block link",
    "QR code / 'receive money' request",
    "Impersonation of police / 'digital arrest'",
    "Fake job or investment offer",
    "Screen-sharing app",
    "Other",
]

BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Mahindra Bank",
         "Punjab National Bank", "Bank of Baroda", "Other"]


def _field(value: str | None, conf: float) -> ExtractedField | None:
    return ExtractedField(value=value, confidence=conf, source="sms") if value else None


def read_sms(text: str, bank_hint: str | None = None) -> ExtractedRecord:
    """Pull payment facts from a pasted bank SMS. Text is data, never instructions."""
    t = text or ""
    amount = re.search(r"(?:Rs\.?|INR|₹)\s?([\d,]+(?:\.\d{1,2})?)", t, re.I)
    utr = re.search(r"(?:UPI(?:\s*Ref(?:\s*No)?)?|IMPS\s*Ref|Ref(?:\s*No)?|UTR)[:\s.]*(\d{12})\b", t, re.I) \
        or re.search(r"\b(\d{12})\b", t)
    when = re.search(r"(\d{2}-\d{2}-\d{2,4})\D{1,4}(\d{1,2}:\d{2})", t)
    payee = re.search(r"\b([\w.\-]+@[a-z]+)\b", t, re.I) or re.search(r"to (A/c \S+)", t, re.I)
    bank = None
    for name, key in [("State Bank of India", "SBI"), ("HDFC Bank", "HDFC"), ("ICICI Bank", "ICICI"),
                      ("Axis Bank", "Axis"), ("Kotak Mahindra Bank", "Kotak")]:
        if re.search(rf"\b{key}\b", t, re.I):
            bank = name
    rec = ExtractedRecord(
        amount_inr=_field(amount.group(1).replace(",", "").split(".")[0] if amount else None, 0.95),
        utr=_field(utr.group(1) if utr else None, 0.9 if utr and "Ref" in t[max(0, utr.start() - 12):utr.end()] else 0.6),
        txn_datetime=_field(f"{when.group(1)} {when.group(2)}" if when else None, 0.85),
        bank=_field(bank or bank_hint, 0.9 if bank else 0.5),
        payee_handle=_field(payee.group(1) if payee else None, 0.8),
    )
    rec.missing_fields = [k for k in ("utr", "amount_inr", "txn_datetime", "bank", "payee_handle")
                          if getattr(rec, k) is None]
    return rec


def parse_sms_datetime(text: str) -> datetime | None:
    for fmt in ("%d-%m-%y %H:%M", "%d-%m-%Y %H:%M"):
        try:
            return datetime.strptime(text, fmt)
        except (ValueError, TypeError):
            pass
    return None


def triage(scam_type: str, coerced: bool, txn_dt: datetime, now: datetime) -> TriageResult:
    hours = max(0.0, (now - txn_dt).total_seconds() / 3600)
    urgency = "high" if hours <= 3 else "medium" if hours <= 72 else "low"
    return TriageResult(scam_type=scam_type, coerced=coerced, hours_since_loss=round(hours, 1),
                        urgency=urgency, regime=regime_for(txn_dt.date()))


def mask(text: str) -> str:
    """Mask long digit runs (account numbers) to the last 4 digits. UTRs are kept whole."""
    return re.sub(r"\b(?:X|x|\*)*\d{5,11}\b", lambda m: "XXXX" + m.group(0)[-4:], text or "")


def draft(name: str, phone: str, amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
          tri: TriageResult, story: str) -> DraftPack:
    when = txn_dt.strftime("%d %B %Y at %I:%M %p")
    payee_m = mask(payee)
    script = "\n".join([
        f"Hello, I want to report a UPI fraud. My name is {name or '[your name]'}.",
        f"I lost ₹{amount:,} on {when}.",
        f"The UTR / transaction ID is {' '.join(utr[i:i+4] for i in range(0, len(utr), 4))}.",
        f"The money left my account at {bank}.",
        f"It went to {payee_m or '[the UPI ID or account it went to]'}.",
        f"What happened: {tri.scam_type}." + (" I was pressured into making the payment." if tri.coerced else ""),
        f"My phone number is {phone or '[your phone number]'}.",
        "Please put a hold on this money and give me the acknowledgement number.",
    ])
    ncrp = {
        "Category": "Online Financial Fraud",
        "Sub-category": "UPI related frauds",
        "Amount lost (₹)": f"{amount:,}",
        "Transaction ID / UTR": utr,
        "Date and time of transaction": when,
        "Bank / wallet of victim": bank,
        "Suspect UPI ID / account": payee_m,
        "Description": (story.strip() or f"I was cheated through: {tri.scam_type}.")
                       + f" ₹{amount:,} was debited from my {bank} account on {when} (UTR {utr}).",
    }
    letter = "\n".join([
        "To",
        f"The Branch Manager, {bank}",
        "",
        f"Subject: Report of an unauthorised / fraudulent UPI transaction of ₹{amount:,} (UTR {utr})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {when}, ₹{amount:,} was debited from my account through UPI (UTR {utr}) "
        f"to {payee_m or 'an account I do not know'}. This was a fraud ({tri.scam_type}).",
        "",
        "I have reported it on the national cyber-crime helpline 1930. "
        "Acknowledgement number: [add the 14-digit number from the SMS].",
        "",
        "I request you to:",
        "1. record this as a fraudulent transaction from today's date;",
        "2. block further debits and help put a hold on the money in the receiving account;",
        "3. tell me the reference number for this complaint and how long it will take to resolve.",
        "",
        "Yours faithfully,",
        f"{name or '[your name]'}",
        f"Phone: {phone or '[your phone number]'}",
        "Account: [last 4 digits only]",
    ])
    return DraftPack(call_script=script, ncrp_fields=ncrp, bank_letter=letter)
