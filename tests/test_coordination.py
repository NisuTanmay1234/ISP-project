"""The agents behind Step 1 and the later steps, alone and working together through the coordinator."""
import base64
from datetime import datetime

import pytest

from agents import coordinator
from agents.documents import documents
from agents.guidance import guidance
from agents.intake import intake
from agents.review import review
from agents.shared.models import Attachment
from tests.test_server import CASE, base, call  # noqa: F401  (shared server fixture)

NOW = datetime(2027, 1, 6, 10, 30)
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452")


def chat(answers, lang="en"):
    msgs, r = [], coordinator.intake_turn([], lang, NOW)
    for a in answers:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = coordinator.intake_turn(msgs, lang, NOW)
    return r


def test_handoff_intake_then_triage_then_guidance():
    r = chat(["Someone on AnyDesk took 15,000 rupees from my SBI account an hour ago", "upi", "no", "no", "no",
              "AnyDesk, I have removed it now", "Asha"])
    assert r["done"] and r["urgent"]  # classified as urgent from the time it happened
    assert r["guidance"]["urgent"] and any("screen-sharing" in s for s in r["guidance"]["steps"])
    assert "This is urgent" in r["reply"] and guidance.is_safe(r["reply"])


def test_contradiction_is_asked_about():
    r = chat(["fake KYC call", "yesterday 2 pm", "25000", "it was ₹30,000 in total actually"])
    assert r["slot"] == "clarify_amount" and "₹25,000" in r["reply"] and "₹30,000" in r["reply"]
    r = chat(["fake KYC call", "yesterday 2 pm", "25000", "it was ₹30,000 in total actually", "the first one"])
    assert r["fields"]["amount"]["value"] == 25000


def test_unauthorised_debit_is_recognised():
    r = chat(["Money was taken from my HDFC account by net banking without my permission"])
    assert r["fields"]["scam_type"]["value"].startswith("Unauthorised")
    assert r["fields"]["payment"]["value"] == "Net banking / IMPS / NEFT"


def test_guidance_never_says_anything_unsafe():
    for unsafe in ["Please share your OTP here with me", "You will get your money back", "We have reported this to the police"]:
        assert not guidance.is_safe(unsafe)
    for urgency in ("high", "medium", "low"):
        g = guidance.advise(None if urgency == "medium" else
                            coordinator.classify("Fake KYC call", "no", "2027-01-06T10:00" if urgency == "high" else "2026-12-01T10:00", "", NOW), "hi")
        assert g.steps and all(guidance.is_safe(s) for s in g.steps)


def test_review_errors_and_warnings():
    issues = {(i.field, i.level) for i in review.check({"story": "x", "scam_type": "Fake KYC call", "amount": "abc",
                                                           "datetime": "2027-02-01", "utr": "12"}, NOW)}
    assert {("amount", "error"), ("datetime", "error"), ("utr", "error")} <= issues
    ok = review.check({"story": "x", "scam_type": "Fake KYC call", "amount": "25000", "datetime": "2027-01-05T14:00",
                       "utr": "412809375521", "bank": "State Bank of India", "coerced": "no"}, NOW)
    assert ok == []


def test_documents_checklist_and_file_checks(tmp_path):
    assert any("caller" in x for x in documents.checklist("Fake KYC call"))
    assert documents.check("a.png", PNG) is None
    assert documents.check("a.exe", b"MZ\x90\x00") and documents.check("a.png", b"")
    assert documents.check("big.pdf", b"%PDF-" + b"0" * (5 * 1024 * 1024))
    att = documents.save("../../etc/passwd.png", PNG, root=tmp_path)
    assert isinstance(att, Attachment) and "/" not in att.name and documents.exists(att, tmp_path)


def test_endpoints(base, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(documents, "UPLOADS", tmp_path)
    s, r = call(base, "POST", "/api/intake", {"messages": [], "lang": "hi"})
    assert s == 200 and "नमस्ते" in r["reply"] and r["speech"]
    s, r = call(base, "POST", "/api/intake/review", {"values": {"story": "x"}})
    assert s == 200 and not r["ok"]
    s, r = call(base, "POST", "/api/advice", {"about": {"scam_type": "Fake KYC call", "datetime": "2027-01-06T10:00"}})
    assert s == 200 and r["guidance"]["urgent"] and r["documents"]
    s, att = call(base, "POST", "/api/upload", {"name": "proof.png", "data": base64.b64encode(PNG).decode()})
    assert s == 200 and att["kind"] == "png"
    assert call(base, "POST", "/api/upload", {"name": "x.txt", "data": base64.b64encode(b"hello").decode()})[0] == 400
    s, view = call(base, "POST", "/api/case", {**CASE, "ack": "", "attachments": [att]})
    assert s == 200 and view["attachments"][0]["name"] == "proof.png"
    fake = {**att, "id": "0" * 16}
    assert call(base, "POST", "/api/case", {**CASE, "attachments": [fake]})[0] == 400
    s, upd = call(base, "POST", f"/api/case/{view['case_id']}/update", {"outcome": "reported_official", "ack": "31201260012345"})
    assert s == 200 and upd["ack"] == "31201260012345"


def test_errors_reveal_nothing_internal(base):  # noqa: F811
    s, r = call(base, "POST", "/api/case", {"about": "not a dict"})
    assert s in (400, 422) and "detail" not in r and "Traceback" not in str(r)
    s, d = call(base, "POST", "/api/drafts", {k: v for k, v in CASE.items() if k in ("about", "proof", "details")})
    assert s == 200 and "agents" not in d


def test_urgent_advice_comes_early_and_only_once():
    r = chat(["I lost money on a refund link", "today at 9:45 am"])
    assert "calling 1930 now" in r["reply"] and r["urgent"] and r["slot"] == "amount"
    assert "1 9 3 0" in r["speech"] and "₹" not in r["speech"]  # said digit by digit, never as "one thousand nine hundred"
    r = chat(["I lost money on a refund link", "today at 9:45 am", "5000"])
    assert "calling 1930 now" not in r["reply"]


def test_new_scam_types_reach_guidance_and_documents():
    from agents.shared import demo
    from agents.intake import intake
    assert intake._scam("I called a customer care number I found on Google") == "Fake customer care"
    assert intake._scam("my boss messaged from a new number asking for gift cards") == "Impersonation (relative, friend or boss)"
    assert intake._scam("I ordered a phone on OLX and paid the seller") == "Online shopping / marketplace"
    assert intake._scam("the instant loan app keeps threatening me") == "Fake loan app"
    for t in demo.SCAM_TYPES[:-1]:
        assert t in guidance.BY_TYPE and t in documents.BY_TYPE and t in intake.FOLLOWUP, t


@pytest.mark.parametrize("when,recent", [("today at 9 am", True), ("yesterday evening at 7", False), ("today", False)])
@pytest.mark.parametrize("lang", ["en", "hi"])
def test_just_happened_is_only_said_for_a_recent_payment(lang, when, recent):
    """Issue #85: someone threatened into paying yesterday was told "Because this just happened"."""
    msgs = [{"role": "agent", "slot": "story", "text": ""},
            {"role": "user", "text": f"A fake police officer threatened me and I paid 15000 rupees {when}"}]
    hi, reply = lang == "hi", coordinator.intake_turn(msgs, lang, NOW)["reply"]
    assert (intake.URGENT_NOW[hi] in reply) == recent and (intake.URGENT_SOON[hi] in reply) != recent
