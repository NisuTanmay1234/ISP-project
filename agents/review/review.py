"""Review and Validation agent: checks the summary the person is about to confirm on step 1.

Errors stop confirmation (a wrong format, a date in the future, nothing about what happened, no amount).
Warnings are shown but don't block (no time of day, no UTR yet, an unusually large amount).
Missing details that later steps still ask for (bank, UTR, payee) are warnings, not errors.
"""
from __future__ import annotations

import re
from datetime import datetime

from agents.shared import demo
from agents.shared.models import ReviewIssue

M = {
    "story": ("Tell us in a few words what happened.", "कुछ शब्दों में बताएँ कि क्या हुआ।"),
    "scam_type": ("Choose the type of scam.", "स्कैम का प्रकार चुनें।"),
    "amount": ("Add the amount that left your account.", "आपके खाते से गई राशि लिखें।"),
    "amount_bad": ("The amount should be a number of rupees, like 25000.", "राशि रुपयों में एक संख्या होनी चाहिए, जैसे 25000।"),
    "amount_big": ("That's a very large amount. Check it once more.", "यह बहुत बड़ी राशि है। एक बार फिर जाँच लें।"),
    "datetime": ("Add the date the money left your account.", "पैसा जाने की तारीख़ लिखें।"),
    "future": ("This date is after today.", "यह तारीख़ आज के बाद की है।"),
    "old": ("Check the year.", "साल जाँचें।"),
    "time": ("Add the time if you can; your bank SMS shows it.", "हो सके तो समय भी लिखें; यह बैंक के SMS में होता है।"),
    "utr": ("A UTR has exactly 12 digits.", "UTR में ठीक 12 अंक होते हैं।"),
    "utr_none": ("No UTR yet. Your bank SMS or the payment app shows it; you can add it later.",
                 "अभी UTR नहीं है। यह बैंक के SMS या पेमेंट ऐप में होता है; आप इसे बाद में जोड़ सकते हैं।"),
    "phone": ("A mobile number has 10 digits and starts with 6, 7, 8 or 9.", "मोबाइल नंबर 10 अंकों का होता है और 6, 7, 8 या 9 से शुरू होता है।"),
    "name": ("Use letters only for the name.", "नाम में सिर्फ़ अक्षर लिखें।"),
    "bank": ("Choose the bank the money left from, if you know it.", "अगर पता हो तो वह बैंक चुनें जिससे पैसा गया।"),
    "coerced": ("Tell us if you were threatened or forced to pay.", "बताएँ कि क्या आपको धमकाकर या मजबूर करके पैसे दिलवाए गए।"),
    "card_utr": ("You chose card payment but gave a UPI reference. Check the payment method.",
                 "आपने कार्ड पेमेंट चुना पर UPI संदर्भ नंबर दिया। पेमेंट का तरीका जाँचें।"),
}


def check(v: dict, now: datetime, lang: str = "en") -> list[ReviewIssue]:
    hi = 1 if lang == "hi" else 0
    out: list[ReviewIssue] = []
    add = lambda f, lvl, key: out.append(ReviewIssue(field=f, level=lvl, message=M[key][hi]))  # noqa: E731
    g = lambda k: str(v.get(k) or "").strip()  # noqa: E731
    if not g("story"):
        add("story", "error", "story")
    if g("scam_type") not in demo.SCAM_TYPES:
        add("scam_type", "error", "scam_type")
    amt = g("amount").replace(",", "").replace("₹", "")
    if not amt:
        add("amount", "error", "amount")
    elif not re.fullmatch(r"\d+(\.\d{1,2})?", amt) or float(amt) <= 0:
        add("amount", "error", "amount_bad")
    elif float(amt) > 10_000_000:
        add("amount", "warning", "amount_big")
    when = g("datetime")
    if not when:
        add("datetime", "error", "datetime")
    else:
        try:
            dt = datetime.fromisoformat(when if "T" in when else when + "T00:00")
            if dt.date() > now.date() or ("T" in when and dt > now):
                add("datetime", "error", "future")
            elif dt.year < 2020:
                add("datetime", "error", "old")
            elif "T" not in when:
                add("datetime", "warning", "time")
        except ValueError:
            add("datetime", "error", "datetime")
    utr = re.sub(r"\s", "", g("utr"))
    if utr and not re.fullmatch(r"\d{12}", utr):
        add("utr", "error", "utr")
    elif not utr:
        add("utr", "warning", "utr_none")
    if utr and g("payment") == "Debit or credit card":
        add("payment", "warning", "card_utr")
    phone = re.sub(r"[\s-]", "", g("phone"))
    if phone and not re.fullmatch(r"(\+91)?[6-9]\d{9}", phone):
        add("phone", "error", "phone")
    if g("name") and not re.fullmatch(r"[A-Za-z\u0900-\u097F .'-]{2,60}", g("name")):
        add("name", "error", "name")
    if g("bank") not in demo.BANKS:
        add("bank", "warning", "bank")
    if g("coerced") not in ("yes", "no", "not_sure"):
        add("coerced", "warning", "coerced")
    return out
