"""The synthetic test set (plan #8, issue #10): every scenario folder is complete and consistent."""

import json
import re
from datetime import datetime

import pytest

from agents.shared.demo import BANKS, SCAM_TYPES
from agents.shared.models import ExtractedRecord, TriageResult
from agents.tracker.tracker import regime_for
from scenarios import generate

CASES = generate.case_dirs()
QUESTION_IDS = {"amount", "when", "method", "coerced", "what_happened", "utr", "bank", "payee"}  # prompts/intake_questions.json (#35)
HARD_FLAGS = {"blurry", "cropped", "two_transfers", "missing_utr"}


def expected(case):
    return generate.load_expected(case / "expected.json")


def answers(case):
    return json.loads((case / "answers.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_scenario_folder_is_complete(case):
    exp = expected(case)  # also validates every field (generate.validate_expected)
    assert exp["case_id"] == case.name
    assert (case / "sms.txt").read_text(encoding="utf-8") == generate.sms_text(exp), "run scenarios/generate.py"
    assert (case / "screenshot.png").exists() == ("sms_only" not in exp["flags"])
    assert exp["bank"] in BANKS and exp["scam_type"] in SCAM_TYPES
    assert exp.get("persona") and exp.get("story")


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_expected_validates_against_models(case):
    exp = expected(case)
    rec = ExtractedRecord.model_validate(generate.to_record(exp).model_dump())
    assert rec.amount_inr.value == str(exp["amount_inr"])
    assert ("utr" in rec.missing_fields) == ("missing_utr" in exp["flags"])
    when = datetime.fromisoformat(exp["txn_datetime"])
    TriageResult(scam_type=exp["scam_type"], coerced=exp["coerced"], hours_since_loss=0, urgency="high",
                 regime=regime_for(when.date()))


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_answers_cover_every_question(case):
    exp, ans = expected(case), answers(case)
    assert set(ans) == QUESTION_IDS
    assert all(isinstance(v, str) and v.strip() for v in ans.values())
    if exp["utr"]:
        assert exp["utr"] in re.sub(r"\s", "", ans["utr"])
    else:
        assert not re.search(r"\d{12}", re.sub(r"\s", "", ans["utr"]))
    if exp["language"] == "hi":
        assert re.search(r"[\u0900-\u097F]", ans["what_happened"]), "Hindi case needs Hindi answers"
    for text in ans.values():  # victims are never asked for these, so no answer contains them
        assert not re.search(r"\b(OTP|PIN|CVV|password)\b", text, re.I)


def test_set_covers_core_and_harder_cases():
    exps = [expected(c) for c in CASES]
    core = [e for e in exps if not set(e["flags"]) & HARD_FLAGS and e["language"] == "en"]
    assert len(core) >= 6
    assert core[0]["persona"].startswith("Sunita, 52") and core[0]["amount_inr"] == 45000
    flags = set().union(*(e["flags"] for e in exps))
    assert HARD_FLAGS <= flags
    assert any(e["language"] == "hi" for e in exps)
    regimes = [regime_for(datetime.fromisoformat(e["txn_datetime"]).date()) for e in exps]
    assert regimes.count("pre_2027") >= 2 and regimes.count("from_2027") >= 2
    assert any(e["coerced"] for e in exps)
