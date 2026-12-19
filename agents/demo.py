"""Deterministic, clearly simulated provider for no-key demonstrations.

This module never calls an external model. Outputs are templates and regex-based
parsing only; they must not be described as AI-generated or authoritative.
"""
import re
from agents.models import ExtractedField, ExtractedRecord, DraftPack, CheckResult

FIELDS = ("utr", "amount_inr", "txn_datetime", "bank", "payee_handle")

def extract_demo_evidence(text: str = "", image_bytes: bytes | None = None, mime_type: str = "image/png") -> ExtractedRecord:
    if image_bytes:
        raise ValueError("Screenshot OCR is not available in simulated demo mode. Paste synthetic SMS text instead.")
    if not text.strip():
        raise ValueError("Paste a synthetic bank SMS first.")
    source = "sms"
    patterns = {
        "utr": r"(?i)(?:UPI\s*(?:Ref(?:erence)?|Txn(?:\s*ID)?|ID)?|UTR)\s*[:#-]?\s*([A-Z0-9]{8,24})",
        "amount_inr": r"(?i)(?:INR|Rs\.?|₹)\s*([0-9,]+(?:\.\d{1,2})?)",
        "txn_datetime": r"(?i)(\d{1,2}[-/]\w{3,9}[-/]\d{2,4}(?:\s+at)?\s+\d{1,2}:\d{2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\s+\d{1,2}:\d{2})",
        "bank": r"(?i)(?:from|at)\s+([A-Z][A-Za-z0-9 &.-]{1,35}?)(?:\s+account|\s+a/c|\s+on\s+|[.,;]|$)",
        "payee_handle": r"(?i)([A-Z0-9._-]{2,}@[A-Z0-9.-]{2,})",
    }
    values = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        value = match.group(1).strip(" .,:;") if match else None
        if key == "amount_inr" and value:
            value = value.replace(",", "")
        values[key] = ExtractedField(value=value, confidence=0.65 if value else 0.0, source=source)
    return ExtractedRecord(**values, missing_fields=[k for k in FIELDS if not getattr(ExtractedRecord(**values), k).value])

def draft_demo_documents(record, triage) -> DraftPack:
    def val(key):
        item = getattr(record, key).value
        return str(item) if item not in (None, "") else "[NOT PROVIDED]"
    facts = {
        "UTR / reference": val("utr"),
        "Amount": val("amount_inr"),
        "Transaction date/time": val("txn_datetime"),
        "Bank / app": val("bank"),
        "Payee handle": val("payee_handle"),
        "Incident type": triage.scam_type,
    }
    lines = "\n".join(f"- {k}: {v}" for k, v in facts.items())
    call = ("I wish to report a suspected cyber financial fraud. Please guide me on recording the incident.\n"
            "I have reviewed the following transaction details:\n" + lines +
            "\nI can provide supporting evidence through the official process. Please share the acknowledgement/reference number.")
    fields = {k: v for k, v in facts.items()}
    letter = ("Subject: Request to register and review a disputed transaction\n\n"
              "Dear Bank Support Team,\n\n"
              "I am reporting a transaction that I believe may be fraudulent. Please register this as a dispute, "
              "review the transaction, and advise me of the official next steps.\n\n"
              + lines + "\n\nPlease provide a service request number and written update.\n\nRegards,\n[Your name]")
    return DraftPack(call_script=call, ncrp_fields=fields, bank_letter=letter)

def check_demo_drafts(drafts, known_facts=None) -> CheckResult:
    content = (drafts.call_script + " " + drafts.bank_letter + " " + " ".join(drafts.ncrp_fields.values())).lower()
    flags = []
    checks = {
        "OTP request": r"\b(?:share|send|tell|provide)\s+(?:me\s+)?(?:your\s+)?otp\b",
        "PIN request": r"\b(?:share|send|tell|provide)\s+(?:me\s+)?(?:your\s+)?pin\b",
        "password request": r"\b(?:share|send|tell|provide)\s+(?:me\s+)?(?:your\s+)?password\b",
        "fee request": r"\b(?:pay|transfer)\s+(?:a\s+)?(?:recovery|processing)\s+fee\b",
        "recovery guarantee": r"\b(?:guaranteed|guarantee)\s+recovery\b",
        "false filing claim": r"\b(?:complaint|report)\s+(?:has been|was)\s+filed\b",
        "false freeze claim": r"\bfunds?\s+(?:has been|have been)\s+frozen\b",
    }
    for label, pattern in checks.items():
        if re.search(pattern, content):
            flags.append(label)
    return CheckResult(passed=not flags, problems=flags)
