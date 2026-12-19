"""Demo mode: code stand-ins for the AI agents, so the app runs with no API key.

- read_sms: a regex reader standing in for the Extractor (issue #11)
- triage: simple rules standing in for the Triage agent (issue #13)
- draft: fixed templates standing in for the Drafter (issue #14)
- restoration_claim / escalation_letter: templates for the letters unlocked on step 7 (issue #21)

All sample data is synthetic: names, amounts, UTRs and UPI IDs are made up. The sample
list follows wireframe 03a and stays a placeholder until issue #10 defines the six scenarios.
Replace each function when its agent is built; the app only depends on the models in
agents/models.py.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from agents.models import DraftPack, ExtractedField, ExtractedRecord, TriageResult
from agents.prechecks import fmt_inr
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

BANK_SHORT = {"State Bank of India": "SBI", "HDFC Bank": "HDFC", "ICICI Bank": "ICICI", "Axis Bank": "Axis",
              "Kotak Mahindra Bank": "Kotak", "Punjab National Bank": "PNB", "Bank of Baroda": "BoB"}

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


def mask(text: str) -> str:
    """Mask long digit runs (account numbers) to the last 4 digits. UTRs are kept whole."""
    return re.sub(r"\b(?:X|x|\*)*\d{5,11}\b", lambda m: "XXXX" + m.group(0)[-4:], text or "")


def spaced_utr(utr: str) -> str:
    return " ".join(utr[i:i + 4] for i in range(0, len(utr), 4))


HI_MONTHS = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
             "नवंबर", "दिसंबर"]


def call_script_lines(amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
                      coerced: bool, name: str = "", phone: str = "") -> dict[str, list[dict]]:
    """The 1930 call script as tagged lines (say / ask / never), in English and Hindi.

    The Hindi text still needs a check by a Hindi speaker (wireframe 05, Hindi).
    """
    bank_s = BANK_SHORT.get(bank, bank)
    payee_m = mask(payee) if payee else ""
    amt = f"₹{fmt_inr(amount)}"
    en, hi = [], []
    if coerced:
        en.append({"tag": "say", "text": "I was threatened and forced to pay. Please treat this as urgent."})
        hi.append({"tag": "say", "text": "मुझे धमकाकर पैसे देने पर मजबूर किया गया। कृपया इसे ज़रूरी मानें।"})
    en.append({"tag": "say", "text": f"I want to report a cyber fraud. I lost {amt}."})
    hi.append({"tag": "say", "text": f"मैं साइबर धोखाधड़ी की शिकायत करना चाहता/चाहती हूँ। मेरे {amt} गए हैं।"})
    en.append({"tag": "say", "text": f"It was a UPI transfer on {txn_dt.day} {txn_dt:%b %Y} at {txn_dt:%H:%M}."})
    hi.append({"tag": "say", "text": f"यह {txn_dt.day} {HI_MONTHS[txn_dt.month - 1]} {txn_dt.year} को "
                                     f"{txn_dt:%H:%M} बजे UPI ट्रांसफ़र था।"})
    to_en = f", to {payee_m}" if payee_m else ""
    to_hi = f", {payee_m} को" if payee_m else ""
    if utr:
        en.append({"tag": "say", "text": f"UTR number {spaced_utr(utr)}, from {bank_s}{to_en}."})
        hi.append({"tag": "say", "text": f"UTR नंबर {spaced_utr(utr)}, {bank_s} से{to_hi}।"})
    else:
        en.append({"tag": "say", "text": f"I don't have the UTR yet. The money went from {bank_s}{to_en}."})
        hi.append({"tag": "say", "text": f"मेरे पास अभी UTR नंबर नहीं है। पैसा {bank_s} से गया{to_hi}।"})
    if name or phone:
        en.append({"tag": "say", "text": f"My name is {name or '[your name]'}. My phone number is "
                                         f"{phone or '[your phone number]'}."})
        hi.append({"tag": "say", "text": f"मेरा नाम {name or '[आपका नाम]'} है। मेरा फ़ोन नंबर "
                                         f"{phone or '[आपका फ़ोन नंबर]'} है।"})
    en.append({"tag": "ask", "text": "Please put a hold on this money and give me the acknowledgement number."})
    hi.append({"tag": "ask", "text": "कृपया इस पैसे पर रोक लगाएँ और मुझे पावती नंबर दें।"})
    en.append({"tag": "never", "text": "Never share your OTP, PIN or card number on this call."})
    hi.append({"tag": "never", "text": "इस कॉल पर कभी भी अपना OTP, PIN या कार्ड नंबर न बताएँ।"})
    return {"en": en, "hi": hi}


def draft(name: str, phone: str, amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
          tri: TriageResult, story: str, ack: str | None = None, account_last4: str = "") -> DraftPack:
    when = txn_dt.strftime("%d %B %Y at %I:%M %p")
    payee_m = mask(payee)
    amt = fmt_inr(amount)
    utr_txt = utr or "not yet known"
    lines = call_script_lines(amount, utr, txn_dt, bank, payee, tri.coerced, name, phone)
    script = "\n".join(f"{x['tag'].upper()}: {x['text']}" for x in lines["en"])
    ncrp = {
        "Category": "Online Financial Fraud",
        "Sub-category": "UPI related frauds",
        "Amount lost (₹)": amt,
        "Date and time of transaction": txn_dt.strftime("%d/%m/%Y %H:%M"),
        "Bank / wallet of victim": bank,
        "Transaction ID / UTR": utr or "Not yet known (ask your bank)",
        "Suspect UPI ID / account": payee_m or "Not known",
        "1930 acknowledgement number": ack or "",
        "Description": (story.strip() + " " if story.strip() else f"I was cheated through: {tri.scam_type}. ")
                       + (f"I was threatened and forced to pay. " if tri.coerced else "")
                       + f"₹{amt} was debited from my {bank} account on {when} (UTR {utr_txt}).",
    }
    letter = "\n".join([
        "To",
        f"The Branch Manager, {bank}",
        "",
        f"Subject: Report of an unauthorised / fraudulent UPI transaction of ₹{amt} (UTR {utr_txt})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {when}, ₹{amt} was debited from my account through UPI (UTR {utr_txt}) "
        f"to {payee_m or 'an account I do not know'}. This was a fraud ({tri.scam_type}).",
        "",
        "I have reported it on the national cyber-crime helpline 1930. "
        f"Acknowledgement number: {ack or '[add the 14-digit number from the SMS]'}.",
        "",
        "I request you to:",
        "1. record this as a fraudulent transaction from today's date;",
        "2. block further debits and help put a hold on the money in the receiving account;",
        "3. tell me the reference number for this complaint and how long it will take to resolve.",
        "",
        "Yours faithfully,",
        f"{name or '[your name]'}",
        f"Phone: {phone or '[your phone number]'}",
        f"Account: {'XXXX' + account_last4 if account_last4 else '[last 4 digits only]'}",
    ])
    return DraftPack(call_script=script, ncrp_fields=ncrp, bank_letter=letter)


def restoration_claim(name: str, amount: int, utr: str, bank: str, ack: str, today: date) -> str:
    return "\n".join([
        "To",
        "The Station House Officer, Cyber Crime Police Station",
        "",
        f"Subject: Request to restore money put on hold, 1930 acknowledgement {ack}",
        "",
        "Dear Sir or Madam,",
        "",
        f"I reported a UPI fraud of ₹{fmt_inr(amount)} (UTR {utr or 'not yet known'}) from my {bank} account "
        f"on the national helpline 1930 (acknowledgement {ack}).",
        "",
        "If any part of this money is on hold in a receiving account, I request you to order its "
        "restoration to my account, following the MHA SOP of 2 January 2026 (Paras 6.1, 6.2 and 11).",
        "",
        "I can share my bank statement and identity proof when asked.",
        "",
        f"Date: {today:%d %B %Y}",
        "Yours faithfully,",
        f"{name or '[your name]'}",
    ])


def escalation_letter(name: str, amount: int, utr: str, bank: str, ack: str, reported_on: date) -> str:
    return "\n".join([
        "To",
        f"The Principal Nodal Officer, {bank}",
        "",
        f"Subject: No reply to my fraud complaint of {reported_on:%d %B %Y} (UTR {utr or 'not yet known'})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {reported_on:%d %B %Y} I reported a fraudulent UPI debit of ₹{fmt_inr(amount)} from my account "
        f"(1930 acknowledgement {ack}). I have not received a resolution.",
        "",
        "Please resolve my complaint and tell me its status in writing. If I do not hear from you, "
        "I will complain to the RBI Ombudsman at cms.rbi.org.in.",
        "",
        "Yours faithfully,",
        f"{name or '[your name]'}",
    ])
