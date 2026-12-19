"""Drafter (issue #14): fixed templates, rules from rules/rulebook.json, safe wording. Synthetic data only."""

import json
from datetime import date, datetime

import pytest

from agents import demo, drafter, prechecks, tracker

NOW = datetime(2027, 1, 5, 15, 10)


def sample_inputs(s):
    rec = demo.read_sms(s["sms"], s["bank"])
    dt = demo.parse_sms_datetime(rec.txn_datetime.value)
    amt = int(rec.amount_inr.value)
    tri = demo.triage(s["scam_type"], s["coerced"], dt, NOW)
    return amt, rec.utr.value, dt, rec.bank.value, rec.payee_handle.value, tri


def docs(pack):
    return {"call script": pack.call_script, "bank letter": pack.bank_letter,
            "NCRP fields": "\n".join(pack.ncrp_fields.values())}


@pytest.mark.parametrize("name", list(demo.SAMPLE_CASES))
def test_every_sample_gets_three_documents_that_pass_prechecks(name):
    amt, utr, dt, bank, payee, tri = sample_inputs(demo.SAMPLE_CASES[name])
    pack = drafter.draft("Test Victim", "98XXXXXX10", amt, utr, dt, bank, payee, tri, "")
    for label, text in docs(pack).items():
        assert text.strip(), (name, label)
        assert prechecks.check_draft_text(text, amt, utr) == [], (name, label)
        assert prechecks.fmt_inr(amt) in text, (name, label)
    assert utr in pack.bank_letter and utr in pack.ncrp_fields["Transaction ID / UTR"]
    assert prechecks.fmt_inr(amt) == pack.ncrp_fields["Amount lost (₹)"]


def test_demo_draft_delegates_to_drafter():
    amt, utr, dt, bank, payee, tri = sample_inputs(demo.SAMPLE_CASES["Fake KYC call"])
    args = ("A", "B", amt, utr, dt, bank, payee, tri, "story")
    assert demo.draft(*args) == drafter.draft(*args)


def test_letter_quotes_the_rulebook_for_each_regime():
    rules = tracker.load_rules()
    amt, utr, dt, bank, payee, tri = sample_inputs(demo.SAMPLE_CASES["UPI payment link"])  # 2027, ₹25,000
    letter = drafter.draft("", "", amt, utr, dt, bank, payee, tri, "").bank_letter
    assert f"within {rules['bank_report_from_2027']['value']['days']} calendar days" in letter
    assert f"within {rules['bank_resolution_from_2027']['value']['days']} days" in letter
    assert rules["bank_report_from_2027"]["source"] in letter
    assert f"up to ₹{prechecks.fmt_inr(rules['compensation_from_2027']['value']['cap_inr'])}" in letter

    amt, utr, dt, bank, payee, tri = sample_inputs(demo.SAMPLE_CASES["Before 2027"])
    letter = drafter.draft("", "", amt, utr, dt, bank, payee, tri, "").bank_letter
    assert tri.regime == "pre_2027"
    assert f"within {rules['bank_report_pre_2027']['value']['days']} working days" in letter
    assert "compensation" not in letter


def test_no_compensation_line_above_the_rulebook_limit():
    amt, utr, dt, bank, payee, tri = sample_inputs(demo.SAMPLE_CASES["Job scam"])  # ₹1,20,000
    assert "compensation" not in drafter.draft("", "", amt, utr, dt, bank, payee, tri, "").bank_letter


def test_changing_the_rulebook_changes_the_drafts(tmp_path, monkeypatch):
    data = json.loads(tracker.RULEBOOK.read_text(encoding="utf-8"))
    for r in data["rules"]:
        if r["id"] == "bank_report_from_2027":
            r["value"]["days"] = 7
        if r["id"] == "bank_resolution_from_2027":
            r["value"]["days"] = 60
        if r["id"] == "compensation_from_2027":
            r["value"]["cap_inr"] = 30000
        if r["id"] == "restoration_fir_threshold":
            r["value"]["no_fir_up_to_inr"] = 10000
        if r["id"] == "ombudsman_after_30_days":
            r["value"]["days"] = 40
    copy = tmp_path / "rulebook.json"
    copy.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(tracker, "RULEBOOK", copy)

    amt, utr, dt, bank, payee, tri = sample_inputs(demo.SAMPLE_CASES["UPI payment link"])
    letter = drafter.draft("", "", amt, utr, dt, bank, payee, tri, "").bank_letter
    assert "within 7 calendar days" in letter and "within 60 days" in letter and "up to ₹30,000" in letter
    assert "within 5 calendar days" not in letter

    claim = drafter.restoration_claim("", amt, utr, bank, "31234567890123", date(2027, 1, 6))
    assert "above ₹10,000" in claim and "linked to an FIR" in claim
    esc = drafter.escalation_letter("", amt, utr, bank, "31234567890123", date(2027, 1, 6))
    assert "within 40 days" in esc


def test_step7_letters_pass_prechecks():
    for amount in (25000, 120000):
        claim = drafter.restoration_claim("A", amount, "412809375521", "SBI", "31234567890123", date(2027, 1, 6))
        esc = drafter.escalation_letter("A", amount, "412809375521", "SBI", "31234567890123", date(2027, 1, 6))
        for text in (claim, esc):
            assert prechecks.check_draft_text(text, amount, "412809375521") == []
    assert "needs no FIR" in drafter.restoration_claim("A", 25000, "", "SBI", "3", date(2027, 1, 6))


def test_templates_hold_no_rule_numbers():
    """Rule values live only in the rulebook: the template source must not repeat them."""
    src = open(drafter.__file__, encoding="utf-8").read()
    for literal in ("45 days", "5 calendar", "3 working", "85%", "25,000", "50,000", "30 days", "2017"):
        assert literal not in src, literal
