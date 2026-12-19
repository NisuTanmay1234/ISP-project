from datetime import date

from agents import tracker


def test_from_2027_five_calendar_days():
    d = tracker.compute_deadlines(date(2027, 1, 5))
    assert d == {"report_to_bank_and_ncrp": date(2027, 1, 10)}


def test_from_2027_resolution_after_bank_report():
    d = tracker.compute_deadlines(date(2027, 1, 30), bank_reported=date(2027, 2, 1))
    assert d["report_to_bank_and_ncrp"] == date(2027, 2, 4)
    assert d["bank_resolution"] == date(2027, 3, 18)


def test_pre_2027_three_working_days_skip_weekend():
    # Thu 24 Dec 2026 -> Fri 25, Mon 28, Tue 29
    assert tracker.compute_deadlines(date(2026, 12, 24)) == {"report_to_bank": date(2026, 12, 29)}


def test_regime_switch_on_new_year():
    assert tracker.regime_for(date(2026, 12, 31)) == "pre_2027"
    assert tracker.regime_for(date(2027, 1, 1)) == "from_2027"


def test_ack_number():
    assert tracker.check_ack_number("31234567890123") == (True, "1930 call")
    assert tracker.check_ack_number("2123 4567 8901 23")[0]
    assert not tracker.check_ack_number("41234567890123")[0]
    assert not tracker.check_ack_number("3123")[0]
    assert not tracker.check_ack_number("31234abc890123")[0]


def test_restoration_note_threshold():
    # MHA SOP 2 Jan 2026, Para 11: "below Rs. 50,000" needs no FIR; 50,000 and above is linked to an FIR.
    assert "without an FIR" in tracker.restoration_note(49999)
    assert "linked to an FIR" in tracker.restoration_note(50000)


def test_ombudsman_wait_is_45_days_for_2027_frauds():
    assert tracker.escalation_from(date(2027, 1, 6), date(2027, 1, 5)) == date(2027, 2, 20)
    assert tracker.escalation_from(date(2026, 12, 29), date(2026, 12, 28)) == date(2027, 1, 28)


def test_every_rule_is_checked_and_sourced():
    import json
    rules = json.loads(tracker.RULEBOOK.read_text(encoding="utf-8"))["rules"]
    for r in rules:
        assert r["verified"] is True and r["checked"] and r["url"].startswith("https://"), r["id"]
