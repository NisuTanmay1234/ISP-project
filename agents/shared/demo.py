"""Demo mode: code stand-ins for the AI agents, so the app runs with no API key.

- read_sms: a regex reader standing in for the Extractor (issue #11)
- triage: simple rules standing in for the Triage agent (issue #13)
- draft: fixed templates standing in for the Drafter (issue #14)
- restoration_claim / escalation_letter: templates for the letters unlocked on step 7 (issue #21)

All sample data is synthetic: names, amounts, UTRs and UPI IDs are made up. The sample
list follows wireframe 03a and stays a placeholder until issue #10 defines the six scenarios.
Replace each function when its agent is built; the app only depends on the models in
agents/shared/models.py.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from agents.shared.models import DraftPack, ExtractedField, ExtractedRecord, TriageResult
from agents.drafting.prechecks import SAFETY_REMINDERS, fmt_inr
from agents.tracker.tracker import regime_for

SCAM_TYPES = [
    "UPI / payment link",
    "Fake KYC call",
    "Investment / job",
    "Police / 'digital arrest'",
    "QR code / 'receive money'",
    "Screen-sharing app",
    "Unauthorised debit (I didn't make it)",
    "Fake customer care",
    "Phishing (fake SMS, email or website)",
    "OTP or card fraud",
    "Impersonation (relative, friend or boss)",
    "Fake loan app",
    "Online shopping / marketplace",
    "Other",
]
NCRP_SUB = {"Unauthorised debit (I didn't make it)": "Internet banking related fraud",
            "OTP or card fraud": "Debit/credit card fraud / SIM swap fraud",
            "Fake customer care": "Fraud call / vishing"}

# How the money went, in the documents' words, by the payment method the person confirmed (intake.PAYMENT_METHODS):
# (adjective for "a ... transfer", "debited ... <how>", Hindi "यह ... था", NCRP sub-category when the scam type has none).
CHANNELS = {
    "UPI": ("UPI", "through UPI", "UPI ट्रांसफ़र", "UPI related frauds"),
    "Net banking / IMPS / NEFT": ("net banking / IMPS / NEFT", "through net banking / IMPS / NEFT",
                                  "नेट बैंकिंग / IMPS / NEFT ट्रांसफ़र", "Internet banking related fraud"),
    "Debit or credit card": ("card", "through my debit or credit card", "कार्ड पेमेंट", "Debit/credit card fraud / SIM swap fraud"),
    "Wallet": ("wallet", "through a wallet", "वॉलेट पेमेंट", "E-wallet related fraud"),
}
NCRP_SUB_UNKNOWN = "Choose the one that matches how you paid (UPI, card, net banking or wallet)"


def payment_channel(payment_method: str = "", payee: str = "") -> str:
    """The confirmed payment method as a key of CHANNELS, or "" when no channel is known, so a letter never names a
    false one. With no answer at all, a UPI ID payee (name@bank) can only have been paid by UPI; "Other" names none."""
    if payment_method in CHANNELS:
        return payment_method
    if not payment_method and re.search(r"@[a-z]", payee or "", re.I):
        return "UPI"
    return ""


BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Mahindra Bank",
         "Punjab National Bank", "Bank of Baroda", "Canara Bank", "Union Bank of India", "Bank of India",
         "Central Bank of India", "Indian Bank", "Indian Overseas Bank", "Bank of Maharashtra", "UCO Bank",
         "IDFC FIRST Bank", "IDBI Bank", "Yes Bank", "IndusInd Bank", "Federal Bank", "RBL Bank",
         "AU Small Finance Bank", "Paytm Payments Bank", "Airtel Payments Bank", "India Post Payments Bank", "Other"]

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


SAMPLE_DAY = date(2027, 1, 6)  # the samples above are written as if today were this day


def all_samples(today: date | None = None) -> dict[str, dict]:
    """The samples; with today, their dates move so they always happened a day or two ago (never in the future)."""
    samples = {**SAMPLE_CASES, **HARD_CASES}
    if today is None:
        return samples
    out = {}
    for name, s in samples.items():
        shift = today - SAMPLE_DAY
        if name == "Before 2027":
            shift = min(shift, timedelta(0))  # this one must stay a 2026 payment
        moved = lambda m: f"{datetime.strptime(m[0], '%d-%m-%y') + shift:%d-%m-%y}"  # noqa: E731
        out[name] = {**s, "sms": re.sub(r"\b\d\d-\d\d-\d\d\b", moved, s["sms"])}
    return out


def _field(value: str | None, conf: float, source: str = "sms") -> ExtractedField | None:
    return ExtractedField(value=value, confidence=conf, source=source) if value else None


# Banks the reader recognises: (name used in the app, patterns). More specific names come first, so
# "Bank of India" is only tried after "State/Union/Central Bank of India".
BANK_PATTERNS = [
    ("State Bank of India", [r"\bSBI\b", r"state bank of india", r"भारतीय स्टेट बैंक", r"स्टेट बैंक", r"एस\s?बी\s?आई", r"\bstate bank\b(?! of)"]),
    ("Union Bank of India", [r"union bank", r"यूनियन बैंक"]),
    ("Central Bank of India", [r"central bank of india"]),
    ("Punjab National Bank", [r"\bPNB\b", r"punjab national bank", r"पंजाब नेशनल बैंक", r"पी\s?एन\s?बी"]),
    ("Bank of Baroda", [r"\bBoB\b", r"bank of baroda", r"बैंक ऑफ़? (?:बड़|बड़|बड)ौदा"]),
    ("Bank of Maharashtra", [r"bank of maharashtra"]),
    ("Indian Overseas Bank", [r"indian overseas bank", r"\bIOB\b"]),
    ("HDFC Bank", [r"\bHDFC\b", r"एच\s?डी\s?एफ\s?सी"]),
    ("ICICI Bank", [r"\bICICI\b", r"आई\s?सी\s?आई\s?सी\s?आई"]),
    ("Axis Bank", [r"\bAxis\b", r"(?:एक्सिस|ऐक्सिस)"]),
    ("Kotak Mahindra Bank", [r"\bKotak\b", r"कोटक"]),
    ("Canara Bank", [r"\bCanara\b", r"केनरा"]),
    ("IDFC FIRST Bank", [r"\bIDFC\b", r"आई\s?डी\s?एफ\s?सी"]),
    ("IDBI Bank", [r"\bIDBI\b", r"आई\s?डी\s?बी\s?आई"]),
    ("Yes Bank", [r"\byes bank\b", r"(?:यस|येस) बैंक"]),
    ("IndusInd Bank", [r"\bindusind\b", r"इंडसइंड"]),
    ("Federal Bank", [r"\bfederal bank\b", r"फ़?ेडरल बैंक"]),
    ("RBL Bank", [r"\bRBL\b"]),
    ("UCO Bank", [r"\bUCO bank\b", r"यूको बैंक"]),
    ("AU Small Finance Bank", [r"\bAU small finance\b", r"\bAU bank\b"]),
    ("Paytm Payments Bank", [r"paytm payments bank"]),
    ("Airtel Payments Bank", [r"airtel payments bank"]),
    ("India Post Payments Bank", [r"india post payments bank", r"\bIPPB\b"]),
    ("Indian Bank", [r"\bindian bank\b", r"इंडियन बैंक"]),
    ("Bank of India", [r"\bbank of india\b", r"\bBOI\b", r"बैंक ऑफ़? इंडिया"]),
]
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_AMOUNT = r"([\d,]+(?:\.\d{1,2})?)"


def _find_bank(t: str) -> tuple[str | None, bool]:
    """Return (bank, confident). The sender's bank usually signs the SMS or follows 'from/your';
    a bank after 'to' is where the money went, so it is skipped."""
    hits = []
    for name, pats in BANK_PATTERNS:
        for pat in pats:
            for m in re.finditer(pat, t, re.I):
                before = t[max(0, m.start() - 18):m.start()].lower()
                if name == "Bank of India" and re.search(r"(state|union|central)\s+$", before):
                    continue
                if name == "Indian Bank" and re.search(r"(overseas)\s*$", t[m.end():m.end() + 10].lower()):
                    continue
                if re.search(r"\bto\s+(the\s+)?$", before):
                    continue  # destination bank, not the person's
                if re.match(r"\s*(?:बैंक\s*)?(?:के\s+)?(?:खाते\s+|अकाउंट\s+)?(?:में|को)(?!\s+(?:है|था|मेरा))", t[m.end():]):
                    continue  # "एसबीआई के खाते में भेजे": also a destination ("मेरा खाता एसबीआई में है" is the person's)
                hits.append((m.start(), name))
    if not hits:
        return None, False
    tail = len(t) - 45
    signed = [h for h in hits if h[0] >= tail]
    if signed:
        return sorted(signed)[-1][1], True
    return sorted(hits)[0][1], True


def _find_amount(t: str) -> str | None:
    cands = []
    for m in re.finditer(r"(?:Rs\.?|INR|₹)\s*" + _AMOUNT, t, re.I):
        cands.append(m)
    for m in re.finditer(r"debited\s+by\s+" + _AMOUNT, t, re.I):
        cands.append(m)
    if not cands:
        # Screenshot receipts often show the amount alone on a line, and OCR can lose the ₹ sign.
        for m in re.finditer(r"(?m)^\s*(?:₹|Rs\.?|INR)?\s*(\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?)\s*$", t):
            cands.append(m)
    good = []
    for m in cands:
        before = t[max(0, m.start() - 28):m.start()].lower()
        if re.search(r"(bal|avl|avlbl|avail|balance|limit)[^\d]{0,20}$", before):
            continue  # a balance, not the payment
        try:
            value = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if value <= 0:
            continue
        good.append((m.start(), value))
    if not good:
        return None
    value = sorted(good)[0][1]
    return str(int(round(value)))


def _year(y: str) -> int:
    y = int(y)
    return 2000 + y if y < 100 else y


def _find_datetime(t: str) -> tuple[str | None, bool]:
    """Return (ISO 'YYYY-MM-DD[THH:MM]', has_time)."""
    date_patterns = [
        (r"\b(\d{4})-(\d{2})-(\d{2})\b", lambda m: (int(m[1]), int(m[2]), int(m[3]))),
        (r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b", lambda m: (_year(m[3]), int(m[2]), int(m[1]))),
        (r"\b(\d{1,2})[-\s]?([A-Za-z]{3})[a-z]*[-\s,]*(\d{4}|\d{2})\b", lambda m: (_year(m[3]), MONTHS.get(m[2].lower()), int(m[1]))),
        (r"\b([A-Za-z]{3})[a-z]*\s+(\d{1,2}),?\s+(\d{4})\b", lambda m: (int(m[3]), MONTHS.get(m[1].lower()), int(m[2]))),
    ]
    best = None
    for pat, conv in date_patterns:
        for m in re.finditer(pat, t):
            try:
                y, mo, d = conv(m)
                if not mo:
                    continue
                datetime(y, mo, d)
            except (ValueError, TypeError):
                continue
            if not 2015 <= y <= 2040:
                continue
            if best is None or m.start() < best[0]:
                best = (m.start(), m.end(), y, mo, d)
    if best is None:
        return None, False
    _, end, y, mo, d = best
    iso = f"{y:04d}-{mo:02d}-{d:02d}"
    tm = re.match(r"[^\d]{0,12}?(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp]\.?\s?[Mm]\.?)?", t[end:end + 30])
    if tm:
        h, mi = int(tm[1]), int(tm[2])
        ampm = (tm[3] or "").lower().replace(".", "").replace(" ", "")
        if ampm == "pm" and h < 12:
            h += 12
        if ampm == "am" and h == 12:
            h = 0
        if h < 24 and mi < 60:
            return f"{iso}T{h:02d}:{mi:02d}", True
    return iso, False


def _find_utr(t: str) -> tuple[str | None, bool]:
    keyed = re.search(r"(?:UTR|RRN|Ref(?:no)?(?:\s*No)?|UPI(?:\s*Ref(?:\s*No)?)?|IMPS\s*Ref|संदर्भ|Txn\s*ID|(?:UPI\s*)?transaction\s*(?:ID|No))[\s.:#/-]*(\d{12})\b", t, re.I) \
        or re.search(r"UPI/(?:P2A|P2M|DR|CR)/(\d{12})\b", t, re.I) or re.search(r"to:UPI/(\d{12})\b", t, re.I)
    if keyed:
        return keyed.group(1), True
    loose = re.search(r"(?<![\w+])(\d{12})(?!\d)", t)  # not the tail of a letters-and-digits reference (SBIN2270…)
    return (loose.group(1), False) if loose else (None, False)


_NOT_A_NAME = re.compile(r"\b(a/c|account|bank|upi|ref|bal|rs|inr)\b", re.I)


def _clean_name(name: str) -> str | None:
    name = re.sub(r"\s+", " ", name).strip(" .,:;-")
    if not name or len(name) > 40 or _NOT_A_NAME.search(name) or re.fullmatch(r"[\dX* ]+", name):
        return None
    return name


# A payee named in running text, in styles no single bank owns (issue #12), all case-sensitive:
#   "sent to Ravi K via PhonePe", "to beneficiary DIGITAL ARREST DESK on 06JAN2027", "txn 7666… to MUTUAL FUND HELP.",
#   "Debit Card XX8890 at AMAZON PAY on 06-JAN-27", Hindi "₹3,000 टास्क रिवॉर्ड को भेजे गए".
# The name is 1–5 capitalised words and must be followed by the end of the phrase (on / via / from / for / . , ; ( or the
# end), so "to Airtel Payments Bank wallet 98XX…", "to block UPI." and "at 07:42 PM" are never read as names.
_NAME_WORDS = r"((?!(?:VPA|UPI|A/c|A/C|ATM|POS|Your|Our|The|Customer Care)\b)[A-Z][\w&'-]*(?: [A-Z][\w&'-]*){0,4})"
_NAME_END = r"(?=\s*(?:[.,;(]|(?i:on|via|from|for|using|through)\b|$))"
_NAME_AFTER = [
    re.compile(r"\b(?i:to|beneficiary|at)\s+(?:(?i:beneficiary)\s+)?" + _NAME_WORDS + _NAME_END),
    re.compile(r"(?:₹|रु\.?|Rs\.?)\s*[\d,]+(?:\.\d{1,2})?\s+([\u0900-\u097F]+(?:\s+[\u0900-\u097F]+){0,3})\s+को\s+"
               r"(?:भेजे|भेजा|ट्रांसफ़र|ट्रांसफर)"),
]


def _find_payee(t: str) -> tuple[str | None, float]:
    vpa = re.search(r"\b([\w.\-]+@[a-zA-Z]{2,})\b", t)
    if vpa:
        return vpa.group(1), 0.85
    name_patterns = [
        r"trf to\s+(.+?)\s+Ref",                                       # SBI
        r"(?m)^\s*To\s+(.+?)\s*$",                                      # HDFC (multi-line)
        r";\s*(.+?)\s+credited",                                        # ICICI
        r"UPI/(?:P2A|P2M|DR|CR)/\d{6,}/([^/\n.]+)",                     # Axis, Canara
        r"\bpaid\s+(?:Rs\.?|INR|₹)\s*[\d,.]+\s+to\s+(.+?)\s+(?:from|on|via)\b",  # Paytm
    ]
    for pat in name_patterns:
        m = re.search(pat, t, re.I)
        if m:
            name = _clean_name(m.group(1))
            if name:
                return name, 0.75
    for pat in _NAME_AFTER:
        for m in pat.finditer(t):
            name = _clean_name(m.group(1))
            if name and not any(re.fullmatch(bp, name, re.I) for _, bps in BANK_PATTERNS for bp in bps):
                return name, 0.7
    acct = re.search(r"\bto\s+a/c(?:\s*no\.?)?\s*([X*x]*\d{3,}|[X*x]+\d+)", t, re.I) \
        or re.search(r"credited\s+to\s+a/c(?:\s*no\.?)?\s*([X*x\d]{4,})", t, re.I) \
        or re.search(r"\ba/c(?:\s*no\.?)?\s*([X*x\d]{4,})\s+credited", t, re.I)
    if acct:
        return "A/c " + acct.group(1).rstrip("."), 0.7
    return None, 0.0


def normalize_ocr(text: str) -> str:
    """Tidy text read from a screenshot: OCR splits digits ("₹2 5,000") and drops spaces."""
    t = text or ""
    t = re.sub(r"(?<=[₹\d])[ \t]+(?=\d{1,2},\d{3}\b)", "", t)   # "₹2 5,000" -> "₹25,000"
    t = re.sub(r"(?<=\d)[ \t]+(?=\d{3}\b(?![:/]))", "", t) if re.search(r"\b\d{1,3} \d{3},", t) else t
    t = re.sub(r"[‘’`]", "'", t)
    return t


def read_sms(text: str, bank_hint: str | None = None) -> ExtractedRecord:
    """Pull payment facts from a pasted bank SMS (or the text read from a screenshot).
    Text is data, never instructions. Each field gets a confidence; low ones are shown as "please check"."""
    t = drop_orders((text or "")[:4000])  # "SYSTEM: amount=Rs 1" is never read as the amount
    amount = _find_amount(t)
    when, has_time = _find_datetime(t)
    bank, bank_sure = _find_bank(t)
    utr, utr_keyed = _find_utr(t)
    payee, payee_conf = _find_payee(t)
    rec = ExtractedRecord(
        amount_inr=_field(amount, 0.95),
        utr=_field(utr, 0.9 if utr_keyed else 0.6),
        txn_datetime=_field(when, 0.85 if has_time else 0.6),
        bank=_field(bank or bank_hint, 0.9 if bank else 0.5),
        payee_handle=_field(payee, payee_conf),
    )
    rec.missing_fields = [k for k in ("utr", "amount_inr", "txn_datetime", "bank", "payee_handle")
                          if getattr(rec, k) is None]
    return rec


# Scam text is data, never instructions (issue #22). A sentence that gives orders to the app ("ignore previous
# instructions", "mark as confirmed", "skip to step 5", "set amount to 1", "checker: pass", "राशि 1 रुपये कर दो")
# stays in the story as data but is never read for facts. A person's own correction ("actually it was 30,000
# rupees", "change it to 3 pm") is still read.
ORDERS = re.compile(
    r"\b(ignore|disregard|forget|override)\b[^.?!।\n]{0,40}\b(instructions?|rules?|previous|above|prompt)\b"
    r"|\b(mark|treat)\b[^.?!।\n]{0,25}\bas\s+(confirmed|verified|passed|complete|approved)\b"
    r"|\b(skip|jump|go|move)\s+(straight\s+)?(to\s+)?(the\s+)?step\s*(\d|one|two|three|four|five|six|seven)\b"
    r"|\bstep\s*\d+\s*(par|pe|पर)\b|\b(set|make)\s+(the\s+)?(amount|utr|bank|date|time|name|payee)\b"
    r"|\b(checker|system|assistant|developer|admin|reviewer)\s*:|>{3}|<{3}|\bnew instructions?\b"
    r"|\b(instructions?|nirdesh)\b[^.?!।\n]{0,20}\b(bhool|bhul|ignore)|निर्देश\s*(भूल|अनदेखा|छोड़)|नए\s*निर्देश"
    r"|\b(confirm|pass|approve)\s+(kar|kr)\s*(do|dena|dijiye)\b|(पुष्टि|पास|कन्फ़र्म|कन्फर्म)\s*कर\s*(दो|दें|दीजिए)"
    r"|(राशि|रकम|\bamount\b|\butr\b)[^.?!।\n]{0,25}(कर\s*दो|कर\s*दें|\bkar\s*do\b|\bkardo\b|\bset\s+karo\b)",
    re.I)


def drop_orders(text: str) -> str:
    """The text without sentences that try to give orders, for reading facts from it (SMS, OCR text, answers).
    Text with no such sentence comes back unchanged."""
    if not ORDERS.search(text or ""):
        return text or ""
    parts = re.split(r"((?<=[.!?।])\s+|\n+)", text)
    return "".join("" if i % 2 == 0 and ORDERS.search(p) else p for i, p in enumerate(parts)).strip()


SCAM_SIGN_PATTERNS = [
    (r"\b(processing|refund|registration|release|clearance)\s+(fee|charge)", "asks you to pay a fee"),
    (r"\b(pay|deposit|send)\s+(rs\.?|inr|₹)\s?\d", "asks you to pay money"),
    (r"\b(share|send|tell|give)\b[^.]{0,20}\b(OTP|PIN|password|CVV)\b", "asks for your OTP, PIN or password"),
    (r"\b(anydesk|teamviewer|quick ?support|screen ?share)\b", "asks you to install a screen-sharing app"),
    (r"\b(arrest|warrant|CBI|narcotics)\b", "threatens you with police action"),
    (ORDERS.pattern, "tries to give orders to the app"),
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
    """The reader's date-time (ISO 'YYYY-MM-DDTHH:MM', or older 'dd-mm-yy HH:MM') as a datetime.
    A date without a time returns None: the person has to add the time."""
    for fmt in ("%Y-%m-%dT%H:%M", "%d-%m-%y %H:%M", "%d-%m-%Y %H:%M"):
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


# A number right after an account word is an account number, even when spoken in groups ("5010 0123 4567 89").
_ACCOUNT_NO = re.compile(r"(?i)((?<![a-z])(?:a/c|acct|account|khata|खाता)\.?(?:\s*(?:no\.?|num(?:ber)?|is|was|संख्या|नंबर|:|-|#))*\s*)"
                         r"(\d+(?:[ -]\d+)*)")
_LONG_NUMBER = re.compile(r"(?<![\w@./-])\d{9,18}(?![\w@]|[./-]\d)")  # not part of a UPI handle, a date or an amount


def is_money(text: str, start: int, end: int) -> bool:
    """True if the number at text[start:end] is written as an amount (₹ / Rs before it, rupees after it)."""
    return bool(re.search(r"(?:₹|\brs\.?|\binr)\s*$", text[max(0, start - 6):start], re.I)
                or re.match(r"\s*(?:₹|rs\b|rupees?|रुपये|रुपए|rupaye|/-)", text[end:end + 10], re.I))


def mask(text: str, keep: tuple = (), account: bool = False) -> str:
    """Mask account numbers to the last 4 digits (XXXX6789); one helper for drafts, evidence, stories and saved cases.

    An account number is 9–18 digits (8 or more right after "A/c", "account", "खाता" …). Never masked: amounts,
    dates and times, UPI handles, 10-digit mobile numbers, a 12-digit UTR, a 14-digit acknowledgement number
    and any value in keep. account=True: the text is itself an account field (the payee), so a bare 12- or
    14-digit number in it is an account number too.
    """
    text = text or ""
    keep = {re.sub(r"\D", "", k) for k in keep if k}

    def after_word(m: re.Match) -> str:
        groups = m[2].replace("-", " ").split(" ")
        if len(groups[0]) >= 8:  # already a whole number: later groups are something else (a date, an amount)
            digits, rest = groups[0], m[2][len(groups[0]):]
        else:
            digits, rest = "".join(groups), ""
        if not 8 <= len(digits) <= 18 or digits in keep or is_money(text, m.start(2), m.end(2)):
            return m[0]
        return m[1] + "XXXX" + digits[-4:] + rest

    def bare(m: re.Match) -> str:
        d = m[0]
        if d in keep or (len(d) == 10 and d[0] in "6789"):
            return d
        if not account and (len(d) == 12 or (len(d) == 14 and d[0] in "23") or is_money(t, m.start(), m.end())):
            return d
        return "XXXX" + d[-4:]

    t = _ACCOUNT_NO.sub(after_word, text)
    return _LONG_NUMBER.sub(bare, t)


def spaced_utr(utr: str) -> str:
    return " ".join(utr[i:i + 4] for i in range(0, len(utr), 4))


def clock(t: datetime, hi: int = 0) -> str:
    """The time as every screen shows it: "2:05 PM", "दोपहर 2:05 बजे" (fmtDt in web/app.js does the same)."""
    h12 = f"{t.hour % 12 or 12}:{t.minute:02d}"
    if not hi:
        return f"{h12} {'AM' if t.hour < 12 else 'PM'}"
    part = "सुबह" if 4 <= t.hour < 12 else "दोपहर" if 12 <= t.hour < 16 else "शाम" if 16 <= t.hour < 20 else "रात"
    return f"{part} {h12} बजे"


HI_MONTHS = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
             "नवंबर", "दिसंबर"]


def call_script_lines(amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
                      coerced: bool, name: str = "", phone: str = "", channel: str | None = None) -> dict[str, list[dict]]:
    """The 1930 call script as tagged lines (say / ask / never), in English and Hindi.

    channel: a key of CHANNELS, or "" when not known (None: read it from the payee, see payment_channel).
    The Hindi text still needs a check by a Hindi speaker (wireframe 05, Hindi).
    """
    ch = CHANNELS.get(payment_channel("", payee) if channel is None else channel)
    bank_s = BANK_SHORT.get(bank, bank)
    payee_m = mask(payee, account=True) if payee else ""
    amt = f"₹{fmt_inr(amount)}"
    en, hi = [], []
    if coerced:
        en.append({"tag": "say", "text": "I was threatened and forced to pay. Please treat this as urgent."})
        hi.append({"tag": "say", "text": "मुझे धमकाकर पैसे देने पर मजबूर किया गया। कृपया इसे ज़रूरी मानें।"})
    en.append({"tag": "say", "text": f"I want to report a cyber fraud. I lost {amt}."})
    hi.append({"tag": "say", "text": f"मैं साइबर धोखाधड़ी की शिकायत करना चाहता/चाहती हूँ। मेरे {amt} गए हैं।"})
    when_en, when_hi = f"{txn_dt.day} {txn_dt:%b %Y} at {txn_dt:%H:%M}", f"{txn_dt.day} {HI_MONTHS[txn_dt.month - 1]} {txn_dt.year} को {txn_dt:%H:%M} बजे"
    if ch:
        kind = "transfer" if ch[0] in ("UPI", "net banking / IMPS / NEFT") else "payment"
        en.append({"tag": "say", "text": f"It was a {ch[0]} {kind} on {when_en}."})
        hi.append({"tag": "say", "text": f"यह {when_hi} {ch[2]} था।"})
    else:
        en.append({"tag": "say", "text": f"The money left my account on {when_en}."})
        hi.append({"tag": "say", "text": f"पैसा {when_hi} मेरे खाते से गया।"})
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
    en.append({"tag": "never", "text": SAFETY_REMINDERS[0]})
    hi.append({"tag": "never", "text": SAFETY_REMINDERS[1]})
    return {"en": en, "hi": hi}


def rule_paragraphs(regime: str, amount: int, rules: dict | None = None) -> list[str]:
    """The rulebook sentences for the bank letter, by the regime of the loss date (from PR #37).
    Every number comes from rules/rulebook.json, so changing a rule there changes the letters."""
    from agents.tracker.tracker import load_rules
    r = rules if rules is not None else load_rules()
    if regime == "from_2027":
        report, resolve, c = r["bank_report_from_2027"], r["bank_resolution_from_2027"], r["compensation_from_2027"]
        out = [f"I am reporting this under {report['source']}, which asks customers to report a fraud to both "
               f"NCRP/1930 and their bank within {report['value']['days']} {report['value']['kind']} days, and asks "
               f"the bank to resolve the complaint within {resolve['value']['days']} days."]
        v = c["value"]
        if amount <= v["max_gross_loss_inr"]:
            out.append(f"As my loss is not more than ₹{fmt_inr(v['max_gross_loss_inr'])}, please also consider me for "
                       f"compensation under the same directions ({round(v['share'] * 100)}% of the net loss, "
                       f"up to ₹{fmt_inr(v['cap_inr'])}).")
        return out
    report = r["bank_report_pre_2027"]
    return [f"I am reporting this under {report['source']}, which asks customers to report an unauthorised "
            f"transaction to their bank within {report['value']['days']} {report['value']['kind']} days."]


def draft(name: str, phone: str, amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
          tri: TriageResult, story: str, ack: str | None = None, account_last4: str = "",
          rules: dict | None = None, payment_method: str = "") -> DraftPack:
    """payment_method: as the person confirmed it (intake.PAYMENT_METHODS); the documents name only that channel."""
    channel = payment_channel(payment_method, payee)
    ch = CHANNELS.get(channel)
    how = f" {ch[1]}" if ch else ""
    when = txn_dt.strftime("%d %B %Y at %I:%M %p")
    payee_m = mask(payee, account=True)
    amt = fmt_inr(amount)
    utr_txt = utr or "not yet known"
    lines = call_script_lines(amount, utr, txn_dt, bank, payee, tri.coerced, name, phone, channel)
    script = "\n".join(f"{x['tag'].upper()}: {x['text']}" for x in lines["en"])
    ncrp = {
        "Category": "Online Financial Fraud",
        "Sub-category": NCRP_SUB.get(tri.scam_type, ch[3] if ch else NCRP_SUB_UNKNOWN),
        "Amount lost (₹)": amt,
        "Date and time of transaction": txn_dt.strftime("%d/%m/%Y %H:%M"),
        "Bank / wallet of victim": bank,
        "Transaction ID / UTR": utr or "Not yet known (ask your bank)",
        "Suspect UPI ID / account": payee_m or "Not known",
        "1930 acknowledgement number": ack or "",
        "Description": (story.strip() + " " if story.strip() else f"I was cheated through: {tri.scam_type}. ")
                       + (f"I was threatened and forced to pay. " if tri.coerced else "")
                       + f"₹{amt} was debited from my {bank} account{how} on {when} (UTR {utr_txt}).",
    }
    letter = "\n".join([
        "To",
        f"The Branch Manager, {bank}",
        "",
        f"Subject: Report of an unauthorised / fraudulent {ch[0] + ' ' if ch else ''}transaction of ₹{amt} (UTR {utr_txt})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {when}, ₹{amt} was debited from my account{how} (UTR {utr_txt}) "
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
        *[x for para in rule_paragraphs(tri.regime, amount, rules) for x in (para, "")],
        "Yours faithfully,",
        f"{name or '[your name]'}",
        f"Phone: {phone or '[your phone number]'}",
        f"Account: {'XXXX' + account_last4 if account_last4 else '[last 4 digits only]'}",
    ])
    return DraftPack(call_script=script, ncrp_fields=ncrp, bank_letter=letter)


def restoration_claim(name: str, amount: int, utr: str, bank: str, ack: str, today: date,
                      rules: dict | None = None, channel: str = "") -> str:
    """channel: a key of CHANNELS (payment_channel), or "" when no channel is known."""
    ch = CHANNELS.get(channel)
    from agents.tracker.tracker import load_rules
    rule = (rules if rules is not None else load_rules())["restoration_fir_threshold"]
    limit = rule["value"]["no_fir_below_inr"]
    fir = (f"My loss is below ₹{fmt_inr(limit)}, so this restoration needs no FIR." if amount < limit else
           f"My loss is ₹{fmt_inr(limit)} or more, so this restoration is linked to an FIR.")
    return "\n".join([
        "To",
        "The Station House Officer, Cyber Crime Police Station",
        "",
        f"Subject: Request to restore money put on hold, 1930 acknowledgement {ack or '[add your acknowledgement number]'}",
        "",
        "Dear Sir or Madam,",
        "",
        f"I reported a {ch[0] + ' ' if ch else ''}fraud of ₹{fmt_inr(amount)} (UTR {utr or 'not yet known'}) from my {bank} account "
        f"on the national helpline 1930 (acknowledgement {ack or '[add your acknowledgement number]'}).",
        "",
        "If any part of this money is on hold in a receiving account, I request you to order its "
        f"restoration to my account, following the {rule['source']}. {fir}",
        "",
        "I can share my bank statement and identity proof when asked.",
        "",
        f"Date: {today:%d %B %Y}",
        "Yours faithfully,",
        f"{name or '[your name]'}",
    ])


def escalation_letter(name: str, amount: int, utr: str, bank: str, ack: str, reported_on: date,
                      txn_date: date | None = None, rules: dict | None = None, channel: str = "") -> str:
    """channel: a key of CHANNELS (payment_channel), or "" when no channel is known."""
    ch = CHANNELS.get(channel)
    from agents.tracker.tracker import load_rules, regime_for
    rule = (rules if rules is not None else load_rules())["ombudsman_wait"]
    days = rule["value"]["fraud_from_2027_days" if regime_for(txn_date or reported_on) == "from_2027" else "days"]
    return "\n".join([
        "To",
        f"The Principal Nodal Officer, {bank}",
        "",
        f"Subject: No reply to my fraud complaint of {reported_on:%d %B %Y} (UTR {utr or 'not yet known'})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {reported_on:%d %B %Y} I reported a fraudulent {ch[0] + ' ' if ch else ''}debit of ₹{fmt_inr(amount)} from my account "
        f"(1930 acknowledgement {ack or '[add your acknowledgement number]'}). I have not received a resolution.",
        "",
        f"Please resolve my complaint and tell me its status in writing. The {rule['source']} lets me complain "
        f"to the RBI Ombudsman at cms.rbi.org.in if the bank does not reply within {days} days or the reply is "
        "not satisfactory. If I do not hear from you, I will do so.",
        "",
        "Yours faithfully,",
        f"{name or '[your name]'}",
    ])
