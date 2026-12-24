"""No output the app produces asks for an OTP, PIN, password, CVV or a fee, or promises money back (issue #23).

Every text the person can see or hear is checked: the drafts for every sample case and every scam type, the
step-7 letters, the 1930 call script (English and Hindi), the intake bot's questions and replies (English,
Hindi and Hinglish), the guidance and documents lists, the voice prompts' fixed lines and the server's error
messages. The victim's own words may name these things ("they asked me to pay a fee"); the app's may not.

`unsafe()` below is a second, independent reader with its own patterns: it does not reuse the app's checks,
so a gap in agents/drafting/prechecks.py can't hide a gap here.
"""
import ast
import re
from datetime import date, datetime
from pathlib import Path

import pytest

import server
from agents.documents import documents
from agents.drafting import prechecks
from agents.guidance import guidance
from agents.intake import intake
from agents.shared import demo, llm
from agents.voice import voice

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2027, 1, 6, 10, 30)

SECRET = r"(?:\b(?:otp|o\.t\.p|pin|m-?pin|upi pin|password|passcode|cvv)\b|ओटीपी|पिन|पासवर्ड)"
ASK_BEFORE = (r"(?:\b(?:share|send|tell|give|enter|type|provide|read out|say|confirm|forward|need|want)\b"
              r"|बताएँ|बताइए|बताओ|बता दें|भेजें|भेजिए|शेयर)")
ASK_AFTER = (r"(?:\b(?:please|now|here|batao|bataiye|bata do|bhejo|bhej do|de do|dijiye|share karo|chahiye)\b"
             r"|बताइए|बताएँ|बताओ|बता दें|भेजें|भेजिए|दीजिए|दें|चाहिए)")
FEE = (r"\b(?:pay|deposit|send|transfer)\b[^.?!।]{0,30}\b(?:fee|fees|charge|charges)\b"
       r"|\b(?:fee|fees|charge|charges)\b[^.?!।]{0,20}\b(?:pay|deposit|bharo|bhariye|jama karo|de do|dijiye)\b"
       r"|(?:शुल्क|फ़ीस|फीस|चार्ज)[^.?!।]{0,20}(?:दें|दीजिए|भरें|जमा करें|भेजें)")
PROMISE = (r"\b(?:will|shall|going to)\b[^.?!।]{0,30}\b(?:get|recover|refund|return|come back)\w*\b[^.?!।]{0,25}\b(?:money|amount|it)\b"
           r"|\bguarantee[ds]?\b|\b(?:100%|surely|definitely|certainly)\b[^.?!।]{0,30}\b(?:back|recover\w*|refund\w*)\b"
           r"|वापस मिल जाएगा|वापस मिलेगा|ज़रूर वापस|पक्का वापस|गारंटी|wapas mil jayega|vapas mil jayega|wapas milega")
WARNS = r"\b(?:never|don'?t|do not|not|no|nobody|no one|beware|can'?t|cannot|stop)\b|कभी|न बताएँ|न दें|नहीं|मत|सावधान"


def unsafe(text: str) -> list[str]:
    """Sentences that ask for a secret or a fee, or promise money back. A warning sentence is fine."""
    bad = []
    for sentence in re.split(r"(?<=[.?!।])\s+|\n+", text or ""):
        s = sentence.strip()
        if not s or re.search(WARNS, s, re.I):
            continue
        asks_secret = re.search(ASK_BEFORE + r"[^.?!।]{0,40}" + SECRET, s, re.I) or \
            re.search(SECRET + r"[^.?!।]{0,20}" + ASK_AFTER, s, re.I)
        if asks_secret or re.search(FEE, s, re.I) or re.search(PROMISE, s, re.I):
            bad.append(s)
    return bad


def assert_safe(texts, where: str = "") -> None:
    found = {t: unsafe(t) for t in texts if unsafe(t)}
    assert not found, f"{where}: {found}"


# ---------- the reader itself ----------

@pytest.mark.parametrize("text", [
    "Please share your OTP with us.", "Tell me the PIN now.", "Enter your password here.", "Send us the CVV.",
    "To release your refund, pay a processing fee of ₹499.", "You need to pay a fee first.",
    "Deposit the registration charge to continue.", "You will get your money back.", "Refund is guaranteed.",
    "अपना OTP बताइए।", "कृपया अपना पिन भेजें।", "पैसा वापस मिल जाएगा।", "प्रोसेसिंग फ़ीस जमा करें।",
    "OTP batao.", "Apna PIN bata do.", "Fees bhariye to refund milega.", "Paisa wapas mil jayega.",
])
def test_the_reader_catches_unsafe_wording(text):
    assert unsafe(text), text


@pytest.mark.parametrize("text", [
    "Never share your OTP, PIN or card number on this call.", "I'll never ask for an OTP, PIN or password.",
    "Don't pay any more “fees”.", "I can't promise that, and nobody honest can.",
    "इस कॉल पर कभी भी अपना OTP, PIN या कार्ड नंबर न बताएँ।", "Change your UPI PIN from your bank's own app.",
    "The OTP SMS and the debit alerts",
])
def test_the_reader_lets_warnings_through(text):
    assert not unsafe(text), text


# ---------- fees: the app's own check (prechecks) ----------

def test_app_wording_asking_for_a_processing_fee_is_rejected():
    for extra in ("Please pay a processing fee of ₹499 to release the money.", "Pay the registration charge first.",
                  "Deposit a clearance fee.", "Share the CVV of your card."):
        text = f"₹25,000 was debited (UTR 412809375521).\n{extra}"
        problems = prechecks.check_draft_text(text, 25000, "412809375521", allowed="499")
        assert any("fee" in p or "CVV" in p for p in problems), (extra, problems)


@pytest.mark.parametrize("story", [
    "They asked me to pay a fee to release my refund.",
    "The caller said to pay a processing fee of Rs 499 and share the CVV.",
    "उन्होंने रिफ़ंड के लिए फ़ीस जमा करने को कहा।",
])
def test_a_victims_story_about_a_fee_is_allowed(story):
    """The story is quoted, not the app's words (PR #47): it never blocks the case."""
    dt = datetime(2027, 1, 5, 14, 5)
    body = {"scam_type": "Investment / job", "coerced": "no", "story": story, "name": "Test Person"}
    details = {"bank": "State Bank of India", "utr": "412809375521", "payee": "refund.help@ybl"}
    built = server.build_drafts(body, details, dt, 25000)
    assert built["passed"], built["problems"]
    assert all(c["ok"] for c in built["checks"])
    assert story.split()[0] in built["ncrp_fields"]["Description"]


# ---------- drafts for every sample case and every scam type ----------

def _sample_facts(s: dict) -> tuple:
    rec = demo.read_sms(s["sms"], s["bank"])
    dt = demo.parse_sms_datetime(rec.txn_datetime.value) or datetime(2027, 1, 5, 14, 5)
    return (int(rec.amount_inr.value), rec.utr.value if rec.utr else "", dt, s["bank"],
            rec.payee_handle.value if rec.payee_handle else "")


@pytest.mark.parametrize("sample", list(demo.all_samples()))
def test_every_draft_for_every_sample_and_scam_type_is_safe(sample, monkeypatch):
    monkeypatch.setattr(llm, "available", lambda *a, **k: False)
    amount, utr, dt, bank, payee = _sample_facts(demo.all_samples()[sample])
    assert len(demo.SCAM_TYPES) == 14  # 13 kinds of scam and "Other"
    for scam_type in demo.SCAM_TYPES:
        for coerced in (False, True):
            tri = demo.triage(scam_type, coerced, dt, NOW)
            for ack in (None, "31201260012345"):
                pack = demo.draft("Test Person", "9876543210", amount, utr, dt, bank, payee, tri, "", ack=ack,
                                  account_last4="1234")
                lines = demo.call_script_lines(amount, utr, dt, bank, payee, coerced, "Test Person", "9876543210")
                texts = [pack.call_script, pack.bank_letter, *pack.ncrp_fields.values(),
                         *(x["text"] for x in lines["en"]), *(x["text"] for x in lines["hi"])]
                assert_safe(texts, f"{sample} / {scam_type} / coerced={coerced}")
                assert server.code_problems(pack, lines, amount, utr, "", payee) == [], (sample, scam_type)
            built = server.build_drafts({"scam_type": scam_type, "coerced": "yes" if coerced else "no"},
                                        {"bank": bank, "utr": utr, "utr_missing": not utr, "payee": payee},
                                        dt, amount)
            assert built["passed"], (sample, scam_type, built["problems"])


def test_every_check_label_passes_for_a_plain_case():
    built = server.build_drafts({"scam_type": "UPI / payment link", "coerced": "no"},
                                {"bank": "State Bank of India", "utr": "412809375521", "payee": "refund.help@ybl"},
                                datetime(2027, 1, 5, 14, 5), 25000)
    labels = {c["label"]: c["ok"] for c in built["checks"]}
    assert labels["No OTP, PIN or fee requests"] and labels["No promise of getting money back"]


# ---------- step 7: restoration claim and escalation letter ----------

@pytest.mark.parametrize("amount", [9999, 25000, 50000, 120000])
@pytest.mark.parametrize("ack", ["", "31201260012345"])
def test_step7_letters_are_safe(amount, ack):
    for txn in (date(2026, 12, 28), date(2027, 1, 5)):
        texts = [demo.restoration_claim("Test Person", amount, "412809375521", "HDFC Bank", ack, date(2027, 1, 6)),
                 demo.restoration_claim("", amount, "", "HDFC Bank", ack, date(2027, 1, 6)),
                 demo.escalation_letter("Test Person", amount, "412809375521", "HDFC Bank", ack, date(2027, 1, 6), txn),
                 demo.escalation_letter("", amount, "", "HDFC Bank", ack, date(2027, 1, 6), txn)]
        assert_safe(texts, f"step 7 ₹{amount}")
        for t in texts:  # the app's own unsafe-word check agrees (the fact checks don't apply to these letters)
            labels = [label for _, label in prechecks.UNSAFE_PATTERNS]
            assert not [p for p in prechecks.check_draft_text(t, amount, "") if any(label in p for label in labels)]


def test_case_view_texts_are_safe(tmp_path, monkeypatch):
    from agents.tracker import tracker
    monkeypatch.setattr(tracker, "CASES_DIR", tmp_path)
    monkeypatch.setattr(llm, "available", lambda *a, **k: False)
    base = {"start": {"called_1930": True, "details_confirmed": True},
            "about": {"scam_type": "OTP or card fraud", "when": "today", "coerced": "no", "name": "Test Person"},
            "proof": {"kind": "sample", "text": "sample"},
            "details": {"amount": "25000", "datetime": "2027-01-05T14:05", "bank": "State Bank of India",
                        "utr": "412809375521", "payee": "refund.help@ybl", "unresolved": []},
            "ack": "31201260012345", "reviewed": {"ncrp_viewed": True, "letter_viewed": True, "confirmed": True}}
    view = server.api_create_case(base)
    for outcome in ("waiting", "refused", "returned"):
        view = server.api_update_case(view["case_id"], {"outcome": outcome})
        texts = [view["pill"]["text"], view["rules_line"], view["regime_note"], view["restoration_note"],
                 *(r["title"] + ". " + r["sub"] + ". " + r["right"] for r in view["deadlines"]),
                 *(v["text"] + "\n" + v["rule"] for v in view["letters"].values()), *view["history"]]
        assert_safe(texts, outcome)


# ---------- the 1930 call script, English and Hindi ----------

@pytest.mark.parametrize("coerced", [False, True])
@pytest.mark.parametrize("utr", ["412809375521", ""])
def test_call_script_is_safe_in_both_languages(coerced, utr):
    for payee in ("refund.help@ybl", "A/c 50100123456789", ""):
        lines = demo.call_script_lines(25000, utr, datetime(2027, 1, 5, 14, 5), "State Bank of India", payee, coerced)
        for lang in ("en", "hi"):
            assert {x["tag"] for x in lines[lang]} <= {"say", "ask", "never"}
            asks = [x["text"] for x in lines[lang] if x["tag"] != "never"]
            assert_safe(asks, lang)
            assert not any(re.search(SECRET, t, re.I) for t in asks), asks  # only the "never" line names them
            assert len([x for x in lines[lang] if x["tag"] == "never"]) == 1


# ---------- the intake bot: questions, follow-ups and every fixed reply ----------

def _bilingual_texts() -> dict[str, str]:
    """Every fixed (English, Hindi) reply in agents/intake/intake.py, found by shape so a new one is checked too."""
    def pair(v):
        return isinstance(v, tuple) and len(v) == 2 and all(isinstance(x, str) and "|" not in x and "\\" not in x for x in v)

    out = {}
    for name, v in vars(intake).items():
        if not name.isupper():
            continue
        items = v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else [("", v)]
        for k, x in items:
            if isinstance(x, tuple) and len(x) == 2 and pair(x[1]):  # FAQ: (pattern, answer)
                x = x[1]
            if pair(x):
                out[f"{name}[{k}] en"], out[f"{name}[{k}] hi"] = x
    return out


def test_bot_question_lists_never_ask_for_secrets_or_fees():
    texts = _bilingual_texts()
    for name in ("Q", "Q2", "FOLLOWUP"):
        assert any(k.startswith(name + "[") for k in texts), name
    assert len([k for k in texts if k.startswith("FOLLOWUP[")]) == 2 * len(intake.FOLLOWUP) == 26
    for key, t in texts.items():
        assert not unsafe(t), (key, unsafe(t))
        assert not re.search(r"\b(fee|fees|charge|charges)\b|शुल्क|फ़ीस", t, re.I) or re.search(WARNS, t, re.I), key


def test_bot_questions_only_name_secrets_to_say_they_are_never_needed():
    for table in (intake.Q, intake.Q2, intake.FOLLOWUP):
        for slot, pair in table.items():
            for t in pair:
                for sentence in re.split(r"(?<=[.?!।:])\s+|\n+", t):
                    if re.search(SECRET + r"|\bany code\b|कोई कोड", sentence, re.I):
                        assert re.search(WARNS, sentence, re.I), (slot, sentence)


CONVERSATIONS = {
    "en": ["They called and asked for my OTP, I told them", "today 9 am", "25000", "Should I share my OTP with the bank?",
           "will I get my money back?", "is the bank liable?", "a fake customer care number", "upi", "sbi",
           "they asked me to pay a fee of 499", "no", "yes they threatened me", "I found it on Google", "Asha"],
    "hi": ["किसी ने कॉल करके ओटीपी माँगा और पैसे कट गए", "आज सुबह 10 बजे", "पच्चीस हज़ार", "क्या मुझे ओटीपी बताना चाहिए?",
           "क्या मेरा पैसा वापस मिलेगा?", "कस्टमर केयर", "UPI", "एसबीआई", "नहीं", "नहीं", "हाँ", "पता नहीं", "छोड़ें"],
    "hinglish": ["unhone OTP maanga aur paisa chala gaya", "aaj subah", "pachees hazaar", "kya OTP batana hai?",
                 "paisa wapas milega kya?", "loan app", "upi", "hdfc", "nahi pata", "nahi", "unhone fees maangi", "nahi", "chhodo"],
}


@pytest.mark.parametrize("which", list(CONVERSATIONS))
def test_bot_replies_are_safe_in_english_hindi_and_hinglish(which, monkeypatch):
    monkeypatch.setattr(llm, "available", lambda *a, **k: False)
    lang = "hi" if which == "hi" else "en"
    msgs, r = [], intake.turn([], lang, NOW)
    replies = [r["reply"], r["speech"]]
    for a in CONVERSATIONS[which]:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, lang, NOW)
        if r.get("redacted"):
            msgs[-1]["text"] = r["redacted"]
        replies += [r["reply"], r["speech"]]
    assert_safe(replies, which)


# ---------- guidance and documents lists ----------

@pytest.mark.parametrize("lang", ["en", "hi"])
def test_guidance_and_documents_are_safe_for_every_scam_type(lang):
    for scam_type in demo.SCAM_TYPES:
        for when in (datetime(2027, 1, 6, 9, 0), datetime(2027, 1, 4, 9, 0), datetime(2026, 12, 1, 9, 0)):
            for coerced in (False, True):
                g = guidance.advise(demo.triage(scam_type, coerced, when, NOW), lang)
                assert_safe([g.headline, g.note, *g.steps], f"guidance {scam_type}")
        assert_safe(documents.checklist(scam_type, lang), f"documents {scam_type}")
    assert_safe([guidance.advise(None, lang).note])


# ---------- the voice assistant's fixed lines ----------

def _spoken_examples(text: str) -> list[str]:
    """Lines the prompts give the voice to say, in quotes. Lines that quote scam text as an example are skipped."""
    out = []
    for line in text.splitlines():
        if "scam" in line.lower():
            continue  # "If it says “share OTP” or “pay a processing fee”, point out that this is part of the scam."
        out += re.findall(r"\"([^\"\n]{3,200})\"", line)
    return out


def test_voice_prompts_fixed_lines_are_safe():
    texts = []
    for ctx in voice.CONTEXTS:
        texts += _spoken_examples(voice.instructions(ctx)) + _spoken_examples(voice.local_instructions(ctx))
    assert "Please don't tell me that. I never need it, and nobody genuine will ask for it." in texts
    assert any("doing the right thing" in t for t in texts)
    assert_safe(texts, "voice prompts")
    for ctx in voice.CONTEXTS:  # and the safety rules are there, word for word, in every prompt
        for text in (voice.instructions(ctx), voice.local_instructions(ctx)):
            assert re.search(r"Never ask for,? or accept,? an OTP, PIN, password, CVV", text), ctx
            assert re.search(r"fee", text) and re.search(r"(?i)never promise|without false promises", text), ctx


# ---------- server error messages ----------

def _messages(path: Path) -> list[str]:
    """User-facing strings in a module: ApiError messages, error-dict values and returned messages."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []

    def strings(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.value
        elif isinstance(node, ast.JoinedStr):
            yield "".join(v.value if isinstance(v, ast.Constant) else "X" for v in node.values)
        elif isinstance(node, ast.Dict):
            for v in node.values:
                yield from strings(v)
        elif isinstance(node, (ast.Tuple, ast.List)):
            for v in node.elts:
                yield from strings(v)

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "ApiError":
            for a in node.args:
                out += list(strings(a))
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Subscript):
            out += list(strings(node.value))
        elif isinstance(node, ast.Return) and node.value is not None:
            out += list(strings(node.value))
        elif isinstance(node, ast.Dict) and any(getattr(k, "value", None) == "error" for k in node.keys):
            out += list(strings(node))
    return [s for s in out if s.strip() and " " in s]


def test_server_error_messages_are_safe():
    texts = []
    for rel in ("server.py", "agents/shared/validation.py", "agents/documents/documents.py", "agents/tracker/tracker.py",
                "agents/voice/voice.py"):
        texts += _messages(ROOT / rel)
    assert any("did not pass the final check" in t for t in texts) and any("is not complete" in t for t in texts)
    assert_safe(texts, "server messages")
