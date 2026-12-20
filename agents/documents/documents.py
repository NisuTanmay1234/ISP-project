"""Document Assistance agent: what to keep ready for this kind of scam, and safe storage of supporting files.

Uploads are checked by their first bytes (PNG, JPEG, WebP or PDF only), size (up to 5 MB) and count,
then stored under cases/uploads/ (git-ignored). They are kept as the person's own evidence: nothing here
verifies that a document is genuine, and the app never says it does.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from agents.shared.models import Attachment

UPLOADS = Path(__file__).resolve().parents[2] / "cases" / "uploads"
MAX_BYTES = 5 * 1024 * 1024
MAX_FILES = 6
MAGIC = [(b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpeg"), (b"%PDF-", "pdf")]

BASE = [
    ("Screenshot or SMS of the debit, showing the amount, date and UTR", "डेबिट का स्क्रीनशॉट या SMS, जिसमें राशि, तारीख़ और UTR दिखे"),
    ("Bank statement or passbook page with this transaction", "इस लेन-देन वाला बैंक स्टेटमेंट या पासबुक का पेज"),
    ("An ID proof (Aadhaar, PAN or similar), for the bank and police later", "पहचान पत्र (आधार, PAN या ऐसा कोई), बाद में बैंक और पुलिस के लिए"),
]
BY_TYPE = {
    "UPI / payment link": [("The link or message you received (screenshot)", "आपको मिला लिंक या मैसेज (स्क्रीनशॉट)")],
    "Fake KYC call": [("The caller's phone number and your call log", "कॉल करने वाले का नंबर और आपका कॉल लॉग"),
                      ("Any SMS or link they sent", "उनका भेजा कोई भी SMS या लिंक")],
    "Investment / job": [("Chats with the person (WhatsApp, Telegram) as screenshots", "उस व्यक्ति के साथ चैट (WhatsApp, Telegram) के स्क्रीनशॉट"),
                         ("The website or app name and any receipts it showed", "वेबसाइट या ऐप का नाम और उसमें दिखी कोई भी रसीद")],
    "Police / 'digital arrest'": [("The caller's number and the video-call app they used", "कॉल करने वाले का नंबर और जिस वीडियो-कॉल ऐप का इस्तेमाल हुआ"),
                                  ("Any “notice” or document they sent", "उनका भेजा कोई भी “नोटिस” या दस्तावेज़")],
    "QR code / 'receive money'": [("The QR code image or the chat where it was sent", "QR कोड की इमेज या वह चैट जिसमें वह भेजा गया")],
    "Screen-sharing app": [("The name of the app you installed (AnyDesk, TeamViewer…)", "आपने जो ऐप इंस्टॉल किया उसका नाम (AnyDesk, TeamViewer…)"),
                           ("The caller's phone number", "कॉल करने वाले का नंबर")],
    "Unauthorised debit (I didn't make it)": [("Every debit SMS or alert you didn't make", "हर वह डेबिट SMS या अलर्ट जो आपने नहीं किया"),
                                              ("When you last used your card, UPI or net banking yourself", "आपने आख़िरी बार ख़ुद कार्ड, UPI या नेट बैंकिंग कब इस्तेमाल की")],
    "Fake customer care": [("The number you called and where you found it (screenshot of the search or post)", "आपने जिस नंबर पर कॉल किया और वह कहाँ मिला (सर्च या पोस्ट का स्क्रीनशॉट)"),
                           ("Your call log", "आपका कॉल लॉग")],
    "Phishing (fake SMS, email or website)": [("The SMS, email or website address (screenshot)", "SMS, ईमेल या वेबसाइट का पता (स्क्रीनशॉट)")],
    "OTP or card fraud": [("The OTP SMS and the debit alerts", "OTP वाला SMS और डेबिट अलर्ट"),
                          ("The caller's phone number, if someone called", "अगर किसी ने कॉल किया, तो उसका नंबर")],
    "Impersonation (relative, friend or boss)": [("The fake profile or number and the chat (screenshots)", "नकली प्रोफ़ाइल या नंबर और चैट (स्क्रीनशॉट)")],
    "Fake loan app": [("The app's name and screenshots of its messages or threats", "ऐप का नाम और उसके मैसेज या धमकियों के स्क्रीनशॉट")],
    "Online shopping / marketplace": [("The listing, the seller's profile and your chat (screenshots)", "विज्ञापन, विक्रेता की प्रोफ़ाइल और आपकी चैट (स्क्रीनशॉट)")],
}


def checklist(scam_type: str, lang: str = "en") -> list[str]:
    hi = 1 if lang == "hi" else 0
    return [x[hi] for x in BASE[:1] + BY_TYPE.get(scam_type, []) + BASE[1:]]


def kind_of(data: bytes) -> str | None:
    for magic, kind in MAGIC:
        if data.startswith(magic):
            return kind
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def check(name: str, data: bytes) -> str | None:
    """None if the file can be kept, else a message for the person."""
    if not data:
        return "That file is empty."
    if len(data) > MAX_BYTES:
        return "That file is too large. Files can be up to 5 MB."
    if kind_of(data) is None:
        return "Only photos (PNG, JPEG, WebP) and PDF files can be added."
    return None


def save(name: str, data: bytes, root: Path = UPLOADS) -> Attachment:
    err = check(name, data)
    if err:
        raise ValueError(err)
    kind = kind_of(data)
    root.mkdir(parents=True, exist_ok=True)
    fid = os.urandom(8).hex()
    (root / f"{fid}.{kind}").write_bytes(data)
    clean = re.sub(r"[^\w .()-]", "_", os.path.basename(name or "file"))[:120] or "file"
    return Attachment(id=fid, name=clean, kind=kind, size=len(data))


def exists(att: Attachment, root: Path = UPLOADS) -> bool:
    return (root / f"{att.id}.{att.kind}").is_file()
