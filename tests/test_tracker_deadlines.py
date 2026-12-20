from datetime import date

from agents.tracker import tracker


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


# ---- year ends, the first day of the new regime, month ends and leap years (issue #19) ----

def test_pre_2027_working_days_cross_the_year_end():
    # Wed 30 Dec 2026 -> Thu 31, Fri 1 Jan 2027, (weekend), Mon 4 Jan. The old rule still applies:
    # the regime is set by the loss date, not by the deadline date.
    assert tracker.compute_deadlines(date(2026, 12, 30)) == {"report_to_bank": date(2027, 1, 4)}
    # Thu 31 Dec 2026, the last day of the old regime -> Fri 1, Mon 4, Tue 5 Jan 2027
    assert tracker.compute_deadlines(date(2026, 12, 31)) == {"report_to_bank": date(2027, 1, 5)}


def test_pre_2027_loss_on_a_weekend():
    # Sat 26 Dec 2026 -> Mon 28, Tue 29, Wed 30
    assert tracker.compute_deadlines(date(2026, 12, 26)) == {"report_to_bank": date(2026, 12, 30)}


def test_pre_2027_month_end():
    # Fri 27 Nov 2026 -> Mon 30 Nov, Tue 1 Dec, Wed 2 Dec
    assert tracker.compute_deadlines(date(2026, 11, 27)) == {"report_to_bank": date(2026, 12, 2)}


def test_first_day_of_the_new_regime():
    # Fri 1 Jan 2027: calendar days, weekends count
    assert tracker.compute_deadlines(date(2027, 1, 1)) == {"report_to_bank_and_ncrp": date(2027, 1, 6)}


def test_from_2027_calendar_days_cross_the_year_end():
    d = tracker.compute_deadlines(date(2027, 12, 29), bank_reported=date(2027, 12, 30))
    assert d["report_to_bank_and_ncrp"] == date(2028, 1, 3)
    assert d["bank_resolution"] == date(2028, 2, 13)


def test_from_2027_month_end_with_31_days():
    assert tracker.compute_deadlines(date(2027, 3, 29)) == {"report_to_bank_and_ncrp": date(2027, 4, 3)}


def test_leap_year_february():
    # 2028 is a leap year: 28 Feb + 5 days passes 29 Feb
    assert tracker.compute_deadlines(date(2028, 2, 28)) == {"report_to_bank_and_ncrp": date(2028, 3, 4)}
    assert tracker.compute_deadlines(date(2027, 2, 28)) == {"report_to_bank_and_ncrp": date(2027, 3, 5)}
    # 45 days from 1 Feb: one day earlier in March in a leap year
    assert tracker.compute_deadlines(date(2028, 2, 1), date(2028, 2, 1))["bank_resolution"] == date(2028, 3, 17)
    assert tracker.compute_deadlines(date(2027, 2, 1), date(2027, 2, 1))["bank_resolution"] == date(2027, 3, 18)


def test_resolution_counts_from_the_bank_report_not_the_loss():
    d = tracker.compute_deadlines(date(2027, 1, 5), bank_reported=date(2027, 1, 9))
    assert d["bank_resolution"] == date(2027, 2, 23)


def test_ombudsman_date_crosses_the_year_end():
    # a 2027 fraud waits 45 days (rulebook: ombudsman_wait, checked 19 Dec 2026); an older one 30
    assert tracker.escalation_from(date(2027, 12, 15)) == date(2028, 1, 29)
    assert tracker.escalation_from(date(2026, 12, 15)) == date(2027, 1, 14)
