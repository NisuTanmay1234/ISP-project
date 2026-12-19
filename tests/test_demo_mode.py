import os
from agents.extractor import extract_evidence
from agents.triage import triage_case
from agents.drafter import draft_documents
from agents.checker import check_drafts
from agents.models import ExtractedRecord, ExtractedField, DraftPack
from datetime import datetime, timezone

def test_mock_provider_works_without_anthropic_key(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    record = extract_evidence("SAMPLE ONLY: INR 2,500.00 debited from Demo Bank account XX0000 on 18-Dec-2026 at 14:32. UPI Ref 123456789012.")
    assert record.amount_inr.value == "2500.00"
    assert record.utr.value == "123456789012"
    triage = triage_case(record, datetime(2026,12,18,14,32,tzinfo=timezone.utc), False, "UPI/payment fraud")
    drafts = draft_documents(record, triage)
    check = check_drafts(drafts, {"record": record.model_dump()})
    assert drafts.call_script and drafts.bank_letter and check.passed

def test_mock_provider_refuses_screenshot_ocr(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    try:
        extract_evidence("", b"fake-image", "image/png")
    except ValueError as exc:
        assert "OCR is not available" in str(exc)
    else:
        raise AssertionError("Expected screenshot OCR limitation")

def test_mock_checker_flags_unsafe_draft(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    bad = DraftPack(call_script="Please share your OTP", ncrp_fields={}, bank_letter="Draft")
    result = check_drafts(bad, {})
    assert not result.passed
    assert result.problems
