"""Voice intake bot: fixed questions, answer parsing and the Sarvam AI speech client (ADR 014).

Instead of filling in steps 2 and 3, the victim can talk. The browser asks the fixed questions in
prompts/intake_questions.json, speaks each one (Sarvam text-to-speech), records the spoken answer
and sends it here to be transcribed (Sarvam speech-to-text). This module turns each answer into
PROPOSED field values. Nothing it proposes counts until the victim confirms it on step 4 with a
real click (agents/validation.py checks this again on the server).

- No LLM: answers are parsed by plain code. A transcript is data, never an instruction.
- Never guesses: an answer that can't be parsed is kept as text for the victim to fix on step 4.
- The Sarvam key (SARVAM_API_KEY in .env) is used only here, on the server. Without it, the bot
  runs text-only and everything else works.
- Standard library only (urllib); the multipart body for speech-to-text is built by hand.
"""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
import threading
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

from agents import demo, voice

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = ROOT / "prompts" / "intake_questions.json"

STT_URL = "https://api.sarvam.ai/speech-to-text"
TTS_URL = "https://api.sarvam.ai/text-to-speech"
DEFAULT_STT_MODEL = "saaras:v4"
DEFAULT_TTS_MODEL = "bulbul:v4-flash"  # Sarvam's recommended TTS (docs, Dec 2026); speakers differ from v3
DEFAULT_SPEAKER = "shubh_enhi_ads"  # v4-flash default persona; speaks English and Hindi
LANG_CODES = {"en": "en-IN", "hi": "hi-IN"}
MAX_AUDIO = 5 * 1024 * 1024  # a 25-second answer is far smaller than this
AUDIO_TYPES = {"audio/webm": "webm", "video/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a",
               "video/mp4": "mp4", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav",
               "audio/wave": "wav", "audio/flac": "flac", "audio/aac": "aac"}
METHODS = {"upi_app": "UPI app", "qr": "QR code", "bank_transfer": "Bank transfer", "other": "Other"}
COERCED_LABELS = {"yes": "Yes", "no": "No", "not_sure": "Not sure"}

# Which step-4 row each question's answer is confirmed on.
CONFIRM_KEYS = {"amount": ["amount"], "when": ["datetime"], "method": ["method"], "coerced": ["coerced"],
                "what_happened": ["scam_type", "story"], "utr": ["utr"], "bank": ["bank"], "payee": ["payee"]}


class IntakeError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


# Speech costs credits: a small per-client limit (each question is one speak and one listen).
LIMITER = voice.RateLimiter(per_client=40, per_client_window=60, total=2000, total_window=3600)


# ---------- the fixed questions ----------

def load_questions() -> dict:
    return json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))


def questions_for(lang: str) -> dict:
    lang = lang if lang in LANG_CODES else "en"
    q = load_questions()
    return {
        "lang": lang,
        "opening": q["opening"][lang],
        "closing": q["closing"][lang],
        "questions": [{"id": x["id"], "kind": x["kind"], "text": x[lang], "skip_if": x["skip_if"],
                       "example": x.get("example", {}).get(lang, "")} for x in q["questions"]],
    }


def pending(about: dict, details: dict) -> list[str]:
    """Question ids still to ask, in the file's order: skip any whose field is already filled."""
    state = {"about": about or {}, "details": details or {}}

    def filled(path: str) -> bool:
        group, key = path.split(".", 1)
        v = state[group].get(key)
        return bool(v.strip()) if isinstance(v, str) else bool(v)

    return [x["id"] for x in load_questions()["questions"] if not any(filled(p) for p in x["skip_if"])]


def speakable(item_id: str, lang: str) -> str | None:
    """Only the bot's own lines can be spoken, so the speech endpoint can't be used for other text."""
    q = questions_for(lang)
    if item_id in ("opening", "closing"):
        return q[item_id]
    return next((x["text"] for x in q["questions"] if x["id"] == item_id), None)


# ---------- parsing answers (plain code, never guesses) ----------

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh",
             "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth",
             "nineteenth"]
NUMBER_WORDS = {w: i for i, w in enumerate(_UNITS)} | {w: 20 + 10 * i for i, w in enumerate(_TENS)}
ORDINAL_WORDS = {w: i + 1 for i, w in enumerate(_ORDINALS)} | {"twentieth": 20, "thirtieth": 30}
SCALE_WORDS = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "lac": 100000,
               "million": 1000000, "crore": 10000000}


def words_to_digits(t: str) -> str:
    """English number words to digits: 'twenty five thousand' -> 25000, 'three thirty pm' -> '3 30 pm',
    'four one two eight' -> '4 1 2 8'. Sarvam usually does this already; this covers when it doesn't."""
    t = re.sub(rf"\b({'|'.join(_TENS)})-(\w+)", r"\1 \2", t)
    out: list[str] = []
    total = cur = 0
    last = ""  # "small" (0-19), "tens", "hundred" or "scale" while a number is being read

    def flush():
        nonlocal total, cur, last
        if last:
            out.append(str(total + cur))
        total = cur = 0
        last = ""

    tokens = t.split(" ")
    for i, tok in enumerate(tokens):
        word = tok.strip(",.;:!?")
        nxt = tokens[i + 1].strip(",.;:!?") if i + 1 < len(tokens) else ""
        if word in NUMBER_WORDS or word in ORDINAL_WORDS:
            v = NUMBER_WORDS.get(word, ORDINAL_WORDS.get(word))
            small = v < 20
            if last in ("small", "tens") and not (last == "tens" and small and 0 < v < 10):
                flush()  # "three thirty", "four one": a new number
            cur += v
            last = "small" if small else "tens"
            if word in ORDINAL_WORDS:
                flush()
        elif word in SCALE_WORDS and last:  # "25 thousand" (digits first) is left to parse_amount
            v = SCALE_WORDS[word]
            if v == 100:
                cur = (cur or 1) * 100
                last = "hundred"
            else:
                total += (cur or 1) * v
                cur = 0
                last = "scale"
        elif word in ("and", "a") and last and (nxt in NUMBER_WORDS or nxt in SCALE_WORDS):
            continue
        elif word == "a" and not last and nxt in SCALE_WORDS:
            cur, last = 1, "small"  # "a thousand"
            continue
        else:
            flush()
            out.append(tok)
            continue
        if tok != word:
            flush()  # punctuation ends a number
            out.append(tok[len(word):] if tok.startswith(word) else "")
    flush()
    return " ".join(x for x in out if x != "")


def normalize(text: str) -> str:
    """Devanagari digits to 0-9, nukta dropped (so हज़ार and हजार match), spaces collapsed, lower case,
    English number words to digits."""
    t = unicodedata.normalize("NFC", str(text or "")).translate(DEV_DIGITS)
    t = unicodedata.normalize("NFD", t).replace("\u093c", "")
    t = unicodedata.normalize("NFC", t)
    return words_to_digits(re.sub(r"\s+", " ", t).strip().lower()[:600])


def _words(t: str) -> list[str]:
    return re.findall(r"[a-z0-9'\u0900-\u0963\u0966-\u097f]+", t)  # not the danda । ॥ (sentence ends)


def _has(t: str, keys) -> bool:
    for k in keys:
        if re.fullmatch(r"[a-z0-9 ]+", k):
            if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", t):
                return True
        elif k in t:
            return True
    return False


AMOUNT_UNITS = r"₹|\brs\b\.?|\brs\.|\binr\b|\brupees?\b|\brupaye\b|\brupaiye\b|\brupay\b|\brupiya\b|रुपये|रुपए|रुपया|रुपैया"
MULTIPLIERS = {"thousand": 1000, "hazar": 1000, "hazaar": 1000, "hajar": 1000, "हजार": 1000,
               "lakh": 100000, "lakhs": 100000, "lac": 100000, "लाख": 100000}


TIME_OR_DATE = (r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b"                      # 05/01/2027
                r"|\b\d{1,2}(?:[:.]| )[0-5]\d\s*(?:a\.?\s?m\b\.?|p\.?\s?m\b\.?)"   # 3 30 pm, 3.30 pm
                r"|\b\d{1,2}:\d{2}\b"                                          # 15:30
                r"|\b\d{1,2}\s*(?:a\.?\s?m\b\.?|p\.?\s?m\b\.?|baje|बजे)")           # 3 pm, 3 baje


def parse_amount(text: str) -> int | None:
    t = re.sub(TIME_OR_DATE, " ", normalize(text))  # "25,000 at 3:30 pm": the time isn't an amount
    t = re.sub(r"(?<=\d),(?=\d)", "", t)                 # 25,000
    t = re.sub(r"(?<=\d) (?=\d{3}\b)", "", t)            # 25 000
    t = re.sub(AMOUNT_UNITS, " ", t)
    mult = "|".join(sorted(map(re.escape, MULTIPLIERS), key=len, reverse=True))
    found = re.findall(rf"(\d+(?:\.\d{{1,2}})?)\s*({mult})?", t)
    units = [MULTIPLIERS.get(m, 1) for _, m in found]
    if len(found) > 1 and all(u > 1 for u in units) and units == sorted(set(units), reverse=True):
        return round(sum(float(n) * u for (n, _), u in zip(found, units)))  # "1 lakh 20 thousand"
    values = {round(float(n) * u) for (n, _), u in zip(found, units)}
    if len(values) != 1:
        return None  # nothing, or two different amounts: let the victim say which
    v = values.pop()
    return v if v > 0 else None


MONTHS = {m: i for i, names in enumerate([
    ("jan", "january", "जनवरी"), ("feb", "february", "फरवरी"), ("mar", "march", "मार्च"),
    ("apr", "april", "अप्रैल"), ("may", "मई"), ("jun", "june", "जून"), ("jul", "july", "जुलाई"),
    ("aug", "august", "अगस्त"), ("sep", "sept", "september", "सितंबर", "सितम्बर"),
    ("oct", "october", "अक्टूबर"), ("nov", "november", "नवंबर", "नवम्बर"),
    ("dec", "december", "दिसंबर", "दिसम्बर")], start=1) for m in names}
DAYPARTS = {"morning": "am", "subah": "am", "सुबह": "am", "afternoon": "noon", "dopahar": "noon",
            "dopehar": "noon", "दोपहर": "noon", "evening": "eve", "shaam": "eve", "sham": "eve",
            "शाम": "eve", "night": "night", "raat": "night", "रात": "night"}


def _year(y: str) -> int:
    return 2000 + int(y) if len(y) == 2 else int(y)


def _dates(t: str, today: date) -> tuple[list[date], str]:
    """Every date mentioned, and the text with those dates removed (so '05.01' isn't read as a time)."""
    found: list[date] = []

    def keep(d: date | None) -> str:
        if d:
            found.append(d)
        return " "

    def numeric(m):
        try:
            return keep(date(_year(m.group(3)), int(m.group(2)), int(m.group(1))))
        except ValueError:
            found.append(None)  # a date that doesn't exist: not understood
            return " "

    t = re.sub(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})\b", numeric, t)
    month = "|".join(sorted(map(re.escape, MONTHS), key=len, reverse=True))

    def named(m):
        d, mon, y = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(5), m.group(4), m.group(6))
        try:
            return keep(date(_year(y), MONTHS[mon], int(d)))
        except ValueError:
            found.append(None)
            return " "

    end = r"(?![a-z0-9\u0900-\u097f])"
    t = re.sub(rf"(?:\b(\d{{1,2}})(?:st|nd|rd|th)?\s*({month}){end}\.?,?\s*(\d{{4}})"
               rf"|(?<![a-z\u0900-\u097f])({month}){end}\.?\s*(\d{{1,2}})(?:st|nd|rd|th)?,?\s*(\d{{4}}))", named, t)
    for words, delta in ((("day before yesterday", "parson", "परसों"), 2),
                         (("yesterday", "beeta kal", "kal", "कल"), 1),
                         (("today", "just now", "aaj", "आज", "abhi", "अभी"), 0)):
        for w in words:
            pattern = rf"(?<![a-z0-9\u0900-\u097f]){re.escape(w)}{end}"
            if re.search(pattern, t):
                found.append(today - timedelta(days=delta))
                t = re.sub(pattern, " ", t)
                break
    return found, t


def _time(t: str) -> tuple[int, int] | None:
    part = next((v for k, v in DAYPARTS.items() if _has(t, [k])), None)
    # "3 30 pm" / "15 30" (spoken times after number words became digits) -> "3:30 pm" / "15:30"
    t = re.sub(r"\b(\d{1,2}) ([0-5]\d)\b(?=\s*(?:a\.?\s?m\b|p\.?\s?m\b|baje|बजे))", r"\1:\2", t)
    t = re.sub(r"\b(1[3-9]|2[0-3]) ([0-5]\d)\b", r"\1:\2", t)
    if part:
        t = re.sub(r"\b(\d{1,2}) ([0-5]\d)\b", r"\1:\2", t)
    candidates = list(re.finditer(r"\b(\d{1,2})(?:[:.](\d{2}))?(?!\d)\s*(a\.?\s?m\b\.?|p\.?\s?m\b\.?)?", t))
    if len(candidates) != 1:
        return None
    m = candidates[0]
    h, mins, ampm = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").replace(".", "").replace(" ", "")
    if mins > 59 or h > 23:
        return None
    if ampm:
        if not 1 <= h <= 12:
            return None
        return (h % 12 + (12 if ampm == "pm" else 0), mins)
    if part:
        if part == "am" and 1 <= h <= 11:
            return (h, mins)
        if part == "noon" and (h == 12 or 1 <= h <= 5):
            return (h % 12 + 12, mins)
        if part == "eve" and 4 <= h <= 11:
            return (h + 12, mins)
        if part == "night":
            if 7 <= h <= 11:
                return (h + 12, mins)
            if h == 12 or 1 <= h <= 4:
                return (h % 12, mins)
        return None
    if m.group(2) and (h == 0 or h >= 13):
        return (h, mins)  # 24-hour clock, e.g. 15:30
    return None  # "3:30" alone could be morning or afternoon: don't guess


def when_choice(day: date, at: datetime | None, now: datetime) -> tuple[str, str]:
    """Step 2's 'When did the money leave?' answer, worked out from the date (and time if known)."""
    if day < now.date():
        return "earlier", day.isoformat()
    if at is not None and at <= now:
        hours = (now - at).total_seconds() / 3600
        if hours < 1:
            return "just_now", ""
        if hours <= 2:
            return "1_2_hours", ""
    return "today", ""


def parse_when(text: str, now: datetime) -> dict:
    t = normalize(text)
    dates, rest = _dates(t, now.date())
    days = set(dates)
    if len(days) != 1 or None in days:
        return {}
    day = days.pop()
    if day > now.date():
        return {}  # the money can't have left in the future
    hm = _time(re.sub(r"\d+(?:,\d+)+|\d{3,}", " ", rest))  # amounts like 25,000 aren't times
    out = {}
    at = datetime(day.year, day.month, day.day, *hm) if hm else None
    if at:
        out["details.datetime"] = f"{at:%Y-%m-%dT%H:%M}"
    when, when_date = when_choice(day, at, now)
    out["about.when"], out["about.when_date"] = when, when_date
    return out


def parse_method(text: str) -> str | None:
    t = normalize(text)
    if not t:
        return None
    if _has(t, ["qr", "scan", "scanner", "क्यूआर", "स्कैन"]):
        return "qr"
    if _has(t, ["bank transfer", "neft", "imps", "rtgs", "net banking", "netbanking", "account transfer",
                "बैंक ट्रांसफर", "नेट बैंकिंग"]):
        return "bank_transfer"
    if _has(t, ["upi", "gpay", "google pay", "phonepe", "phone pe", "paytm", "bhim", "app", "यूपीआई", "ऐप", "एप"]):
        return "upi_app"
    return "other"


NOT_SURE = ["not sure", "dont know", "don't know", "do not know", "pata nahi", "pata nahin", "maybe", "shayad",
            "पता नहीं", "पता नही", "शायद"]
YES_WORDS = {"yes", "yeah", "yep", "haan", "han", "haa", "ha", "हाँ", "हां", "हा", "हान"}
NO_WORDS = {"no", "nope", "not", "nahin", "nahi", "nhi", "na", "नहीं", "नही", "ना"}


def parse_yes_no(text: str) -> str | None:
    t = normalize(text)
    if not t:
        return None
    if _has(t, NOT_SURE):
        return "not_sure"
    words = set(_words(t))
    yes, no = bool(words & YES_WORDS), bool(words & NO_WORDS)
    if not yes and not no and words & {"ji", "जी"} and len(words) <= 2:
        yes = True  # "ji" on its own means yes
    if yes == no:
        return None  # neither, or both: don't guess
    return "yes" if yes else "no"


SCAM_KEYWORDS = [
    ("Police / 'digital arrest'", ["police", "arrest", "cbi", "customs", "narcotics", "warrant", "court",
                                   "पुलिस", "गिरफ्तार", "अरेस्ट"]),
    ("Screen-sharing app", ["anydesk", "any desk", "teamviewer", "team viewer", "screen share", "screen sharing",
                            "quick support", "quicksupport", "rustdesk", "स्क्रीन शेयर"]),
    ("Fake KYC call", ["kyc", "केवाईसी", "pan card", "aadhaar", "aadhar", "account blocked", "account block",
                       "blocked", "ब्लॉक"]),
    ("QR code / 'receive money'", ["qr", "scan", "receive money", "क्यूआर", "स्कैन"]),
    ("Investment / job", ["job", "invest", "investment", "trading", "stock", "task", "part time", "part-time",
                          "work from home", "naukri", "नौकरी", "निवेश", "टास्क"]),
    ("UPI / payment link", ["link", "collect request", "payment request", "refund", "लिंक", "रिफंड"]),
]


def parse_scam_type(text: str) -> str:
    t = normalize(text)
    for scam, keys in SCAM_KEYWORDS:
        if _has(t, keys):
            return scam
    return "Other"


DONT_HAVE = ["don't have", "dont have", "do not have", "no utr", "not available", "can't find", "cant find",
             "cannot find", "don't know", "dont know", "do not know", "nahi hai", "nahin hai", "pata nahi",
             "pata nahin", "nahi mila", "nahin mila", "नहीं है", "नही है", "पता नहीं", "नहीं मिला"]


def parse_utr(text: str) -> dict:
    t = normalize(text)
    digits = re.sub(r"\D", "", t)
    if len(digits) == 12:
        return {"details.utr": digits}
    if not digits and _has(t, DONT_HAVE):
        return {"details.utr_missing": True}
    return {}


BANK_KEYS = [
    ("State Bank of India", ["sbi", "state bank", "स्टेट बैंक", "एसबीआई"]),
    ("HDFC Bank", ["hdfc", "एचडीएफसी"]),
    ("ICICI Bank", ["icici", "आईसीआईसीआई"]),
    ("Axis Bank", ["axis", "एक्सिस"]),
    ("Kotak Mahindra Bank", ["kotak", "कोटक"]),
    ("Punjab National Bank", ["pnb", "punjab national", "पीएनबी", "पंजाब नेशनल"]),
    ("Bank of Baroda", ["baroda", "bob", "बडौदा", "बड़ौदा"]),
]


def parse_bank(text: str) -> str | None:
    t = normalize(text)
    found = {name for name, keys in BANK_KEYS if _has(t, keys)}
    return found.pop() if len(found) == 1 else None


UPI_SUFFIXES = {"ybl", "ibl", "axl", "okaxis", "okhdfcbank", "okicici", "oksbi", "paytm", "ptyes", "ptaxis",
                "pthdfc", "ptsbi", "upi", "apl", "yapl", "icici", "hdfcbank", "sbi", "axisbank", "kotak", "kmbl",
                "freecharge", "airtel", "jio", "pnb", "barodampay", "fbl", "idfcbank", "indus", "rbl", "yesbank",
                "waaxis", "wahdfcbank", "wasbi", "waicici", "jupiteraxis", "slice", "naviaxis", "superyes"}


def mask_account(text: str) -> str:
    """Show only the last 4 digits of any 9+ digit (account-like) number. A UPI ID is kept whole."""
    t = re.sub(r"(?<=\d)[ -](?=\d)", "", text or "")
    return re.sub(r"[\w.\-]*@[A-Za-z]+|\d{9,}", lambda m: m.group(0) if "@" in m.group(0) else "XXXX" + m.group(0)[-4:], t)


def parse_payee(text: str) -> dict:
    t = normalize(text)
    spoken = re.sub(r"(?<=\d) (?=\d)", "", re.sub(r"\s+dot\s+", ".", t))
    m = re.search(r"([a-z0-9][a-z0-9._-]{1,60})\s*@\s*([a-z]{2,20})\b", spoken)
    if not m:
        m = re.search(r"([a-z0-9][a-z0-9._-]{1,60})\s+(?:at the rate(?: of)?|at)\s+([a-z]{2,20})\b", spoken)
        if m and m.group(2) not in UPI_SUFFIXES:
            m = None
    if m:
        return {"details.payee": f"{m.group(1)}@{m.group(2)}"}  # a UPI ID: shown whole, even if it has digits
    if _has(t, ["don't know", "dont know", "do not know", "pata nahi", "pata nahin", "पता नहीं", "not sure"]):
        return {"details.payee_unknown": True}
    flat = re.sub(r"(?<=\d)[ -](?=\d)", "", t)
    run = re.search(r"\d{9,}", flat)
    if run:
        return {"details.payee": "A/c XXXX" + run.group(0)[-4:]}
    rest = re.sub(r"(?:last|aakhri|akhri|आखिरी)?\s*\b4\s*(?:digits?|अंक)", " ", flat)
    nums = re.findall(r"\d+", rest)
    if len(nums) == 1 and len(nums[0]) == 4 and _has(t, ["account", "a/c", "khata", "खाता", "खाते", "last", "digit", "अंक"]):
        return {"details.payee": "A/c XXXX" + nums[0]}
    return {}


def parse_answer(qid: str, text: str, now: datetime) -> dict:
    """One answer -> proposed field values (paths like 'details.amount') and what we heard.

    `keys` are the step-4 rows the victim must confirm. An answer we couldn't read still lists its row,
    so the victim sees what was heard and fills the row in on step 4.
    """
    if qid not in CONFIRM_KEYS:
        raise IntakeError(404, "No question with that id.")
    text = re.sub(r"\s+", " ", str(text or "")).strip()[:500]
    fields: dict = {}
    heard = ""
    if qid == "amount":
        v = parse_amount(text)
        fields = {"details.amount": str(v) if v else text[:40]}
        heard = f"₹{demo.fmt_inr(v)}" if v else ""
    elif qid == "when":
        fields = parse_when(text, now)
        if "details.datetime" in fields:
            at = datetime.fromisoformat(fields["details.datetime"])
            heard = f"{at.day} {at:%b %Y, %H:%M}"
        elif fields.get("about.when_date") or fields.get("about.when"):
            d = date.fromisoformat(fields["about.when_date"]) if fields.get("about.when_date") else now.date()
            heard = f"{d.day} {d:%b %Y} (time not clear)"
    elif qid == "method":
        v = parse_method(text)
        fields = {"about.method": v} if v else {}
        heard = METHODS.get(v, "")
    elif qid == "coerced":
        v = parse_yes_no(text)
        fields = {"about.coerced": v} if v else {}
        heard = COERCED_LABELS.get(v, "")
    elif qid == "what_happened":
        if text:
            text = mask_account(text)
            v = parse_scam_type(text)
            fields = {"about.scam_type": v, "about.story": text[:1000]}
            heard = v
    elif qid == "utr":
        fields = parse_utr(text)
        if "details.utr" in fields:
            heard = demo.spaced_utr(fields["details.utr"])
        elif fields.get("details.utr_missing"):
            heard = "I don't have it yet"
        elif text:
            digits = re.sub(r"\D", "", text)
            fields = {"details.utr": (digits or text)[:40]}  # not 12 digits: kept, and shown in red to fix
    elif qid == "bank":
        v = parse_bank(text)
        fields = {"details.bank": v} if v else {}
        heard = v or ""
    elif qid == "payee":
        fields = parse_payee(text)
        text = mask_account(text)  # the spoken account number is never shown or stored whole
        if fields.get("details.payee_unknown"):
            heard = "I don't know"
        elif fields:
            heard = fields["details.payee"]
        elif text:
            fields = {"details.payee": text[:80]}  # not a UPI ID we could read: kept for the victim to fix
    return {"id": qid, "text": text, "fields": fields, "heard": heard, "parsed": bool(heard),
            "keys": CONFIRM_KEYS[qid] if text else []}


# ---------- Sarvam AI (speech-to-text and text-to-speech) ----------

def settings() -> dict:
    voice.load_dotenv()
    return {
        "api_key": os.environ.get("SARVAM_API_KEY", "").strip(),
        "stt_model": os.environ.get("SARVAM_STT_MODEL", DEFAULT_STT_MODEL).strip() or DEFAULT_STT_MODEL,
        "tts_model": os.environ.get("SARVAM_TTS_MODEL", DEFAULT_TTS_MODEL).strip() or DEFAULT_TTS_MODEL,
        "speaker": os.environ.get("SARVAM_TTS_SPEAKER", DEFAULT_SPEAKER).strip() or DEFAULT_SPEAKER,
    }


def status() -> dict:
    s = settings()
    return {"voice": bool(s["api_key"]), "provider": "Sarvam AI", "max_seconds": 25,
            "note": "" if s["api_key"] else "Voice is off: add SARVAM_API_KEY to .env. You can still type."}


def _key() -> str:
    key = settings()["api_key"]
    if not key:
        raise IntakeError(503, "Voice is off: add SARVAM_API_KEY to the .env file and restart the server. "
                               "You can type your answers instead.")
    return key


def multipart(fields: dict[str, str], file_field: str, filename: str, content_type: str, data: bytes,
              boundary: str | None = None) -> tuple[bytes, str]:
    """A multipart/form-data body (RFC 7578), built by hand so the server needs no extra library."""
    boundary = boundary or "----GoldenHour" + secrets.token_hex(12)
    out = []
    for name, value in fields.items():
        out.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    out.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
               f"Content-Type: {content_type}\r\n\r\n".encode() + data + b"\r\n")
    out.append(f"--{boundary}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={boundary}"


def audio_type(content_type: str) -> str | None:
    base = (content_type or "").split(";", 1)[0].strip().lower()
    return base if base in AUDIO_TYPES else None


def stt_request(audio: bytes, content_type: str, lang: str, key: str, model: str = DEFAULT_STT_MODEL,
                boundary: str | None = None) -> urllib.request.Request:
    ctype = audio_type(content_type) or "audio/webm"
    body, mp_type = multipart({"model": model, "mode": "transcribe", "language_code": LANG_CODES.get(lang, "en-IN")},
                              "file", f"answer.{AUDIO_TYPES[ctype]}", ctype, audio, boundary)
    return urllib.request.Request(STT_URL, data=body, method="POST",
                                  headers={"api-subscription-key": key, "Content-Type": mp_type,
                                           "Accept": "application/json"})


def tts_request(text: str, lang: str, key: str, model: str = DEFAULT_TTS_MODEL,
                speaker: str = DEFAULT_SPEAKER) -> urllib.request.Request:
    body = json.dumps({"text": text[:2500], "language_code": LANG_CODES.get(lang, "en-IN"), "model": model,
                       "speaker": speaker, "pace": 0.95}).encode("utf-8")
    return urllib.request.Request(TTS_URL, data=body, method="POST",
                                  headers={"api-subscription-key": key, "Content-Type": "application/json",
                                           "Accept": "application/json"})


SARVAM_ERRORS = {
    400: "Sarvam couldn't use that recording. Please try again, or type your answer.",
    402: "The Sarvam credits have run out. Please type your answers.",
    403: "Sarvam rejected the API key. Check SARVAM_API_KEY in .env. You can type your answers.",
    429: "Too many voice requests right now. Wait a moment, or type your answer.",
}


def _send(req: urllib.request.Request, opener) -> dict:
    try:
        with opener(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise IntakeError(502, SARVAM_ERRORS.get(e.code, "Sarvam's voice service isn't answering. "
                                                         "Please type your answer.")) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise IntakeError(502, "Can't reach Sarvam's voice service. Please type your answer.") from None
    except ValueError:
        raise IntakeError(502, "Sarvam sent a reply we couldn't read. Please type your answer.") from None


def transcribe(audio: bytes, content_type: str, lang: str, opener=urllib.request.urlopen) -> str:
    """Audio bytes -> transcript. The transcript is only ever parsed as data."""
    if not audio:
        raise IntakeError(400, "No sound was recorded. Try again, or type your answer.")
    if len(audio) > MAX_AUDIO:
        raise IntakeError(413, "That recording is too long. Keep answers under 25 seconds.")
    if not audio_type(content_type):
        raise IntakeError(415, "That kind of audio isn't supported. Please type your answer.")
    s = settings()
    data = _send(stt_request(audio, content_type, lang, _key(), s["stt_model"]), opener)
    return str(data.get("transcript") or "").strip()[:500]


_TTS_CACHE: dict[tuple, str] = {}
_TTS_LOCK = threading.Lock()


def speak(text: str, lang: str, opener=urllib.request.urlopen) -> str:
    """Text -> base64 WAV. The bot's lines are fixed, so each is fetched once and then cached."""
    s = settings()
    key = _key()
    cache_key = (text, lang, s["tts_model"], s["speaker"])
    with _TTS_LOCK:
        if cache_key in _TTS_CACHE:
            return _TTS_CACHE[cache_key]
    data = _send(tts_request(text, lang, key, s["tts_model"], s["speaker"]), opener)
    audios = data.get("audios") or []
    joined = "".join(a for a in audios if isinstance(a, str))
    try:
        if not joined or not base64.b64decode(joined, validate=True):
            raise ValueError
    except ValueError:
        raise IntakeError(502, "Sarvam sent no audio. You can read the question instead.") from None
    with _TTS_LOCK:
        _TTS_CACHE[cache_key] = joined
    return joined
