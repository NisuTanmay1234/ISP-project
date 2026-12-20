"""The data contracts in agents/shared/models.py (issue #6)."""

import pytest
from pydantic import ValidationError

import server
from agents.shared.models import ExtractedField, IntakeAnswer
from tests.test_server import CASE


@pytest.mark.parametrize("source", ["screenshot", "sms", "voice", "typed"])
def test_extracted_field_sources(source):
    assert ExtractedField(value="25000", confidence=1.0, source=source).source == source


def test_extracted_field_rejects_unknown_source_and_bad_confidence():
    with pytest.raises(ValidationError):
        ExtractedField(value="25000", confidence=1.0, source="guess")
    for conf in (-0.1, 1.1):
        with pytest.raises(ValidationError):
            ExtractedField(value="25000", confidence=conf, source="sms")


def test_intake_answer_is_a_proposal_until_confirmed():
    # Synthetic answer, as the voice intake bot (#35) would record it.
    a = IntakeAnswer(question_id="amount", transcript="pachees hazaar rupaye", value="25000", source="voice")
    assert a.confirmed is False
    assert IntakeAnswer(question_id="utr", transcript="I don't know", source="typed").value is None
    with pytest.raises(ValidationError):
        IntakeAnswer(question_id="amount", transcript="25000", value="25000", source="sms")


@pytest.mark.parametrize("kind, expected", [("sample", "sms"), ("sms", "sms"), ("manual", "typed"), ("image", "screenshot")])  # screenshots are read in the browser now
def test_confirmed_details_keep_an_honest_source(kind, expected):
    about, details, dt, amount = server.confirmed({**CASE, "proof": {"kind": kind, "text": "x", "has_image": True}})
    rec = server.build_drafts(about, details, dt, amount, source=server.source_for({"kind": kind}))["record"]
    assert {f.source for f in (rec.amount_inr, rec.utr, rec.txn_datetime, rec.bank, rec.payee_handle)} == {expected}
