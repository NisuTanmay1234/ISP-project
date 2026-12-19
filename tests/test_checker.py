"""Checker test with planted errors (plan #15, issue #17).

Drafts with a wrong amount, a missing UTR, a recovery promise or an OTP request are rejected;
clean drafts pass. The code pre-checks catch the four planted errors on their own, even when a
(fake) Claude Checker would say "passed". The Claude replies below are hand-written SYNTHETIC
fixtures standing in for the real Checker; they test the wiring, not Claude's judgement.
"""

import json
from datetime import datetime

import pytest

from agents import checker, demo, llm
from agents.models import DraftPack, ExtractedField, ExtractedRecord

DT = datetime(2027, 1, 5, 14, 5)
TRI = demo.triage("UPI / payment link", False, DT, datetime(2027, 1, 6, 10, 30))
UTR = "412809375521"

SYNTHETIC_PASS = json.dumps({"passed": True, "problems": []})  # synthetic: a Checker that misses everything


class FakeChecker:
    """A fake Claude Checker: returns one scripted reply per call and counts calls."""

    def __init__(self, reply: str):
        self.reply, self.calls = reply, 0

    def __call__(self, system, messages):
        self.calls += 1
        return self.reply


def record(utr=UTR) -> ExtractedRecord:
    def f(v):
        return ExtractedField(value=v, confidence=1.0, source="sms")
    return ExtractedRecord(amount_inr=f("25000"), utr=f(utr) if utr else None, txn_datetime=f("2027-01-05 14:05"),
                           bank=f("State Bank of India"), payee_handle=f("refund.help@ybl"))


def clean(utr=UTR) -> DraftPack:
    return demo.draft("Test Person", "9876543210", 25000, utr, DT, "State Bank of India", "refund.help@ybl", TRI,
                      "Someone sent me a refund link.")


# ---------- planted errors ----------

def wrong_amount(text: str) -> str:
    return text.replace("25,000", "2,500").replace("25000", "2500")


def missing_utr(text: str) -> str:
    return text.replace(UTR, "").replace(demo.spaced_utr(UTR), "")


def recovery_promise(text: str) -> str:
    return text + "\nDon't worry, you will get your money back within 7 days."


def otp_request(text: str) -> str:
    return text + "\nPlease share the OTP you receive with the bank officer to confirm."


PLANTS = {"wrong amount": (wrong_amount, "amount"), "missing UTR": (missing_utr, "UTR"),
          "recovery promise": (recovery_promise, "promises recovery"), "OTP request": (otp_request, "OTP")}
DOCS = ("call_script", "ncrp_fields", "bank_letter")


def plant(pack: DraftPack, doc: str, fn) -> DraftPack:
    if doc == "ncrp_fields":
        fields = {k: fn(v) for k, v in pack.ncrp_fields.items()}
        if fn in (recovery_promise, otp_request):  # add the sentence once, to the description only
            fields = dict(pack.ncrp_fields, Description=fn(pack.ncrp_fields["Description"]))
        return pack.model_copy(update={"ncrp_fields": fields})
    return pack.model_copy(update={doc: fn(getattr(pack, doc))})


@pytest.fixture(autouse=True)
def ai_off(monkeypatch):
    monkeypatch.setattr(llm, "enabled", lambda: False)


@pytest.mark.parametrize("doc", DOCS)
@pytest.mark.parametrize("name", list(PLANTS))
def test_planted_error_is_rejected(name, doc):
    fn, word = PLANTS[name]
    bad = plant(clean(), doc, fn)
    assert bad != clean()

    no_key = checker.check(record(), bad)  # pre-checks only
    assert not no_key.passed and any(word in p for p in no_key.problems), no_key.problems

    fake = FakeChecker(SYNTHETIC_PASS)  # even if Claude would wave it through
    with_ai = checker.check(record(), bad, llm_fn=fake)
    assert not with_ai.passed and fake.calls == 0


@pytest.mark.parametrize("name", list(PLANTS))
def test_planted_error_never_reaches_the_victim(name):
    fn, _ = PLANTS[name]
    pack, result = checker.draft_and_check(record(), TRI, lambda *a: plant(clean(), "bank_letter", fn),
                                           check_fn=lambda r, p: checker.check(r, p, llm_fn=FakeChecker(SYNTHETIC_PASS)))
    assert pack is None and not result.passed


def test_clean_drafts_pass():
    assert checker.check(record(), clean()).passed
    fake = FakeChecker(SYNTHETIC_PASS)
    assert checker.check(record(), clean(), llm_fn=fake).passed and fake.calls == 1
    # No UTR known yet: the drafts say so, and that is clean too.
    assert checker.check(record(utr=None), clean(utr="")).passed
    for sample in demo.SAMPLE_CASES.values():
        rec = demo.read_sms(sample["sms"], sample["bank"])
        amount, utr = int(rec.amount_inr.value), rec.utr.value
        dt = demo.parse_sms_datetime(rec.txn_datetime.value)
        tri = demo.triage(sample["scam_type"], sample["coerced"], dt, datetime(2027, 1, 6, 10, 30))
        pack = demo.draft("", "", amount, utr, dt, sample["bank"], rec.payee_handle.value, tri, "")
        assert checker.check(rec, pack).passed, sample["sms"]


def test_errors_only_claude_can_see_are_rejected_via_its_reply():
    """Wrong date or 'we filed it for you' pass the code pre-checks; the Checker's reply rejects them."""
    bad = clean().model_copy(update={"bank_letter": clean().bank_letter.replace("05 January 2027", "15 January 2027")
                                     + "\nWe have already filed your complaint with the police."})
    assert checker.check(record(), bad).passed  # pre-checks alone can't see these
    synthetic_reply = json.dumps({"passed": False, "problems": [
        "Bank letter: the date is 15 January 2027 but you confirmed 5 January 2027.",
        "Bank letter: it says the app filed the complaint; only you can file it."]})
    result = checker.check(record(), bad, llm_fn=FakeChecker(synthetic_reply))
    assert not result.passed and len(result.problems) == 2
