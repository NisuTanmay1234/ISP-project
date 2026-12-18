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
    assert "no FIR" in tracker.restoration_note(50000)
    assert "linked to an FIR" in tracker.restoration_note(50001)
