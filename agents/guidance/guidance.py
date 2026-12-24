"""Guidance and Safety agent: what this person should do now, for their kind of scam and how recent it is.

Input: the classification (TriageResult, from agents/triage/triage.py) and the payment method. Output: a Guidance
object (agents/shared/models.py), in English or Hindi. Fixed, reviewed sentences only: the assistant never
improvises advice, never asks for an OTP/PIN, never promises money back and never says it reported anything.
"""
from __future__ import annotations

import re

from agents.drafting import prechecks
from agents.shared.models import Guidance, TriageResult

T = {
    "urgent": ("Act now: call 1930 as soon as you can. While the money is still in an account, a quick report "
               "gives the best chance to have it put on hold.",
               "अभी कदम उठाएँ: जितनी जल्दी हो सके 1930 पर कॉल करें। जब तक पैसा किसी खाते में है, जल्दी शिकायत से उस पर रोक लगने की सबसे अच्छी संभावना रहती है।"),
    "soon": ("Call 1930 or file at cybercrime.gov.in today. Money can still be on hold further along the chain.",
             "आज ही 1930 पर कॉल करें या cybercrime.gov.in पर शिकायत दर्ज करें। पैसा आगे के किसी खाते में अभी भी रोका जा सकता है।"),
    "later": ("Report it on cybercrime.gov.in and to your bank. Older payments can still be traced.",
              "cybercrime.gov.in पर और अपने बैंक को शिकायत करें। पुराने पेमेंट का भी पता लगाया जा सकता है।"),
    "bank": ("Call your bank's fraud line (on the back of your card or in the bank app) and ask them to block your "
             "UPI, card or net banking if they could be misused.",
             "अपने बैंक की फ़्रॉड हेल्पलाइन पर कॉल करें (नंबर कार्ड के पीछे या बैंक ऐप में होता है) और ज़रूरत हो तो UPI, कार्ड या नेट बैंकिंग ब्लॉक करवाएँ।"),
    "evidence": ("Keep everything: screenshots, the bank SMS, call logs and chats. Don't delete them.",
                 "सब कुछ सँभालकर रखें: स्क्रीनशॉट, बैंक का SMS, कॉल लॉग और चैट। इन्हें डिलीट न करें।"),
    "secret": ("Never share an OTP, PIN, password or CVV. Banks, 1930 and the police never ask for them, and beware of "
               "anyone who offers to “recover” your money for a fee.",
               "कभी OTP, PIN, पासवर्ड या CVV न बताएँ। बैंक, 1930 और पुलिस इन्हें कभी नहीं माँगते, और फ़ीस लेकर पैसा “वापस दिलाने” वालों से सावधान रहें।"),
    "unsafe": ("If you feel threatened or unsafe, call 112.", "अगर आपको धमकी मिल रही है या आप असुरक्षित महसूस करते हैं, तो 112 पर कॉल करें।"),
    "scope": ("Golden Hour Assistant helps you prepare. Reporting and any action on your money happen only through "
              "1930, cybercrime.gov.in, your bank and the police.",
              "गोल्डन ऑवर असिस्टेंट तैयारी में मदद करता है। शिकायत और पैसे से जुड़ी कोई भी कार्रवाई सिर्फ़ 1930, cybercrime.gov.in, आपके बैंक और पुलिस के ज़रिए होती है।"),
}
BY_TYPE = {
    "UPI / payment link": ("You never need to enter your PIN or scan a QR to receive money. Don't open the link again or approve any new request.",
                           "पैसे पाने के लिए कभी PIN डालने या QR स्कैन करने की ज़रूरत नहीं होती। वह लिंक दोबारा न खोलें और कोई नया अनुरोध मंज़ूर न करें।"),
    "Fake KYC call": ("Banks never update KYC through a call or a link. If you typed a password anywhere, change it from the bank's own app.",
                      "बैंक कभी कॉल या लिंक से KYC अपडेट नहीं करते। अगर आपने कहीं पासवर्ड डाला है, तो बैंक के अपने ऐप से उसे बदलें।"),
    "Investment / job": ("Stop all further payments, even if they ask for a “fee” to release your earnings. Keep the chat, the website and the app name.",
                         "आगे कोई भी पेमेंट न करें, चाहे वे कमाई निकालने के लिए “फ़ीस” माँगें। चैट, वेबसाइट और ऐप का नाम सँभालकर रखें।"),
    "Police / 'digital arrest'": ("Police and government agencies never arrest anyone over a video call or ask for money to close a case.",
                                  "पुलिस और सरकारी एजेंसियाँ कभी वीडियो कॉल पर गिरफ़्तार नहीं करतीं और केस बंद करने के लिए पैसे नहीं माँगतीं।"),
    "QR code / 'receive money'": ("Scanning a QR code only ever sends money. Don't scan any more codes from this person.",
                                  "QR कोड स्कैन करने से हमेशा पैसा जाता है, आता नहीं। इस व्यक्ति के भेजे कोई और कोड स्कैन न करें।"),
    "Screen-sharing app": ("Uninstall the screen-sharing app now, then change your UPI PIN and net-banking password from your bank's own app.",
                           "स्क्रीन-शेयरिंग ऐप अभी अनइंस्टॉल करें, फिर बैंक के अपने ऐप से UPI PIN और नेट-बैंकिंग पासवर्ड बदलें।"),
    "Unauthorised debit (I didn't make it)": ("Block your card, UPI and net banking from the bank's app or fraud line now, so nothing more can be taken.",
                                              "बैंक के ऐप या फ़्रॉड हेल्पलाइन से अभी अपना कार्ड, UPI और नेट बैंकिंग ब्लॉक करें, ताकि और पैसा न जाए।"),
    "Fake customer care": ("Take customer-care numbers only from the company's own app or website, never from a search result or a social-media post. If they made you install an app, uninstall it.",
                           "कस्टमर-केयर नंबर सिर्फ़ कंपनी के अपने ऐप या वेबसाइट से लें, सर्च रिज़ल्ट या सोशल-मीडिया पोस्ट से कभी नहीं। अगर उन्होंने कोई ऐप इंस्टॉल करवाया, तो उसे हटा दें।"),
    "Phishing (fake SMS, email or website)": ("If you typed a password or card details on that page, change the password from your bank's own app and ask the bank to block the card.",
                                              "अगर आपने उस पेज पर पासवर्ड या कार्ड की जानकारी डाली, तो बैंक के अपने ऐप से पासवर्ड बदलें और बैंक से कार्ड ब्लॉक करवाएँ।"),
    "OTP or card fraud": ("Ask your bank to block the card now, from its app or fraud line. An OTP is only for payments you make yourself.",
                          "बैंक के ऐप या फ़्रॉड हेल्पलाइन से अभी कार्ड ब्लॉक करवाएँ। OTP सिर्फ़ उन पेमेंट के लिए होता है जो आप ख़ुद करते हैं।"),
    "Impersonation (relative, friend or boss)": ("Call the real person on the number you already had before you send anything more. Report the fake profile in the app.",
                                                 "कुछ भी और भेजने से पहले असली व्यक्ति को उसी नंबर पर कॉल करें जो आपके पास पहले से था। ऐप में नकली प्रोफ़ाइल की शिकायत करें।"),
    "Fake loan app": ("Don't pay any more “fees” and don't give in to threats about your contacts or photos. Uninstall the app and keep screenshots of the messages.",
                      "और कोई “फ़ीस” न दें और कॉन्टैक्ट या फ़ोटो को लेकर दी गई धमकियों के आगे न झुकें। ऐप हटा दें और मैसेज के स्क्रीनशॉट रखें।"),
    "Online shopping / marketplace": ("Don't pay any more “delivery” or “release” charges. Keep the listing, the seller's profile and the chat.",
                                      "और कोई “डिलीवरी” या “रिलीज़” चार्ज न दें। विज्ञापन, विक्रेता की प्रोफ़ाइल और चैट सँभालकर रखें।"),
}
HEADLINE = {"high": ("This is urgent", "यह ज़रूरी है"), "medium": ("Report it today", "आज ही शिकायत करें"),
            "low": ("What to do next", "आगे क्या करें")}

# A reply is unsafe if it asks for a secret (OTP, PIN, password, CVV) or a fee, promises money back or claims the
# app reported something. The patterns are the drafts' own (agents/drafting/prechecks.py), so the two checks can't
# drift apart. Checked sentence by sentence; a sentence that warns ("never share your OTP") is fine, except that a
# promise of money back or a claim of action is never fine, warning word or not (only "nobody can promise it",
# NO_PROMISE below, is not a promise).
ASK_SECRET, FEE_REQUEST, WARNS = prechecks.ASK_SECRET, prechecks.FEE_REQUEST, prechecks.WARNS
PROMISE = prechecks.RECOVERY_PROMISE
CLAIM = r"\b(we|i) (have )?(reported|filed|frozen|blocked|contacted)\b"
# Saying that nobody can promise the money back is honest, not a promise ("I can't promise you'll get it back",
# "there is no guarantee"). Allowed only when the negation is on the promise itself, judged part by part: in
# "I can't promise, but you will get it back" the part after "but" is still a promise. Sure-words never pass.
NO_PROMISE = (r"\b(?:can'?t|cannot|can not|won'?t|unable to|not able to|no one can|nobody(?: honest)? can|"
              r"no honest (?:person|one) can)\s+(?:\w+\s+){0,2}?(?:promise|guarantee|assure|say for sure)\b"
              r"|\bno(?:body| one)\b[^.?!।]{0,25}\b(?:promise|guarantee)\w*"
              r"|\b(?:there is |there's |with )?no guarantee\b|\bnot guaranteed\b|\bisn'?t guaranteed\b"
              r"|\b(?:guarantee|promise) (?:nahi|nahin)\b|\b(?:koi|kisi ki) guarantee nahi"
              r"|वादा नहीं कर सक|गारंटी नहीं|कोई गारंटी|कोई वादा नहीं")
CONTRAST = r"\s*(?:,|;|—|-)?\s*\b(?:but|however|although|though|yet|still|lekin|par|magar)\b|\s*(?:लेकिन|पर|मगर|फिर भी)\s"
SURE = r"\b(?:definitely|surely|certainly|for sure|100 ?%|pakka|zaroor|guaranteed)\b|ज़रूर|पक्का|निश्चित रूप से"


def promises_money_back(sentence: str) -> bool:
    for part in re.split(CONTRAST, sentence, flags=re.I):
        if not part or not re.search(PROMISE, part, re.I):
            continue
        if re.search(SURE, part, re.I) and not re.search(r"\bnot guaranteed\b|\bisn'?t guaranteed\b", part, re.I):
            return True
        if not re.search(NO_PROMISE, part, re.I):
            return True
    return False


def is_safe(text: str) -> bool:
    if prechecks.unsafe_sentences(text):
        return False
    for sentence in re.split(r"(?<=[.?!।])\s+|\n+", text or ""):
        if promises_money_back(sentence) or re.search(CLAIM, sentence, re.I):
            return False
    return True


def advise(tri: TriageResult | None, lang: str = "en", payment: str = "") -> Guidance:
    hi = 1 if lang == "hi" else 0
    urgency = tri.urgency if tri else "medium"
    steps = [T["urgent" if urgency == "high" else "soon" if urgency == "medium" else "later"][hi], T["bank"][hi]]
    if tri and tri.scam_type in BY_TYPE:
        steps.append(BY_TYPE[tri.scam_type][hi])
    if tri and tri.coerced:
        steps.append(T["unsafe"][hi])
    steps += [T["evidence"][hi], T["secret"][hi]]
    g = Guidance(urgent=urgency == "high", headline=HEADLINE[urgency][hi], steps=steps, note=T["scope"][hi])
    assert all(is_safe(s) for s in g.steps + [g.note])
    return g
