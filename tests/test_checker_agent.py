"""Checker agent wiring with a fake Claude: separate call, only record + drafts in, one redraft.
All Claude replies here are hand-written synthetic fixtures."""

import json
from datetime import datetime

import pytest

from agents import checker, demo, llm
from agents.models import CheckResult, DraftPack, ExtractedField, ExtractedRecord

DT = datetime(2027, 1, 5, 14, 5)
NOW = datetime(2027, 1, 6, 10, 30)
TRI = demo.triage("UPI / payment link", False, DT, NOW)


def rec(utr="412809375521"):
    f = lambda v: ExtractedField(value=v, confidence=1.0, source="sms")  # noqa: E731
    return ExtractedRecord(amount_inr=f("25000"), utr=f(utr) if utr else None, txn_datetime=f("2027-01-05 14:05"),
                           bank=f("State Bank of India"), payee_handle=f("refund.help@ybl"))


def clean_pack(utr="412809375521") -> DraftPack:
    return demo.draft("Test Person", "9876543210", 25000, utr, DT, "State Bank of India", "refund.help@ybl", TRI, "")


class FakeLLM:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, system, messages):
        self.calls.append((system, messages))
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


PASS = json.dumps({"passed": True, "problems": []})


@pytest.fixture(autouse=True)
def ai_off(monkeypatch):
    monkeypatch.setattr(llm, "enabled", lambda: False)


def test_no_key_uses_pre_checks_only():
    assert checker.check(rec(), clean_pack()) == CheckResult(passed=True)


def test_claude_call_has_its_own_prompt_and_only_record_drafts_rules():
    fake = FakeLLM(PASS)
    assert checker.check(rec(), clean_pack(), llm_fn=fake).passed
    system, messages = fake.calls[0]
    assert system.startswith("# Checker") and "You did not write them" in system
    body = messages[0]["content"]
    case = json.loads(body[body.index("<case>\n") + 7:body.index("\n</case>")])
    assert set(case) == {"confirmed_record", "drafts", "rulebook"}
    assert case["confirmed_record"]["amount_inr"] == "25000" and "bank_letter" in case["drafts"]


def test_claude_problems_fail_the_draft():
    fake = FakeLLM(json.dumps({"passed": False, "problems": ["Bank letter: the payee differs from your record."]}))
    r = checker.check(rec(), clean_pack(), llm_fn=fake)
    assert not r.passed and r.problems == ["Bank letter: the payee differs from your record."]
    # "passed" with problems listed is still a fail
    r = checker.check(rec(), clean_pack(), llm_fn=FakeLLM(json.dumps({"passed": True, "problems": ["x"]})))
    assert not r.passed


def test_pre_check_failure_skips_claude():
    fake = FakeLLM()
    bad = clean_pack().model_copy(update={"bank_letter": "You will get your money back. ₹25,000 UTR 412809375521"})
    r = checker.check(rec(), bad, llm_fn=fake)
    assert not r.passed and any("promises recovery" in p for p in r.problems) and fake.calls == []


def test_bad_reply_retried_once_then_fails_closed():
    fake = FakeLLM("looks fine to me", PASS)
    assert checker.check(rec(), clean_pack(), llm_fn=fake).passed and len(fake.calls) == 2
    fake = FakeLLM("looks fine to me", "{still: not json}")
    r = checker.check(rec(), clean_pack(), llm_fn=fake)
    assert not r.passed and "Needs checking" in r.problems[0]


def test_claude_unreachable_falls_back_to_pre_checks():
    assert checker.check(rec(), clean_pack(), llm_fn=FakeLLM(llm.LLMError("down"))).passed


def test_failed_draft_goes_back_to_drafter_once():
    seen = []
    bad = clean_pack().model_copy(update={"bank_letter": "Dear Sir, ₹2,500 was taken."})

    def draft_fn(record, tri, problems):
        seen.append(list(problems))
        return bad if len(seen) == 1 else clean_pack()

    pack, r = checker.draft_and_check(rec(), TRI, draft_fn)
    assert r.passed and pack == clean_pack()
    assert seen[0] == [] and any("amount" in p for p in seen[1])


def test_victim_never_gets_a_draft_that_failed_twice():
    calls = []
    bad = clean_pack().model_copy(update={"call_script": "SAY: Please share the OTP with the officer. ₹25,000 "
                                                         "412809375521"})
    pack, r = checker.draft_and_check(rec(), TRI, lambda *a: calls.append(a) or bad)
    assert pack is None and not r.passed and len(calls) == 2
    assert any("OTP" in p for p in r.problems)


def test_server_hides_failed_drafts(monkeypatch):
    import server
    monkeypatch.setattr(checker, "check", lambda record, pack: CheckResult(passed=False, problems=["NCRP fields: x"]))
    about = {"scam_type": "UPI / payment link", "coerced": "no", "story": ""}
    details = {"amount": "25000", "bank": "State Bank of India", "utr": "412809375521", "payee": "refund.help@ybl"}
    built = server.build_drafts(about, details, DT, 25000)
    assert built["passed"] is False and built["ncrp_fields"] == {} and built["bank_letter"] == ""
    assert built["pack"] is None
