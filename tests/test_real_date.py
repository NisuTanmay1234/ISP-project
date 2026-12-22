"""Issue #79: the app uses the real date in India, and nothing it offers is dated in the future."""
from datetime import date, datetime, timedelta

import pytest

import server
from agents.intake import intake
from agents.shared import demo
from agents.tracker import tracker

NOW = datetime(2026, 12, 22, 10, 30)


def talk(*said, now=NOW, lang="en", at=None):
    """The conversation so far, one answer after another; returns the last reply."""
    msgs, r = [], intake.turn([], lang, now)
    for text in said:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]},
                 {"role": "user", "text": text, **({"at": at} if at else {})}]
        r = intake.turn(msgs, lang, now)
    return r


def when(r):
    return r["fields"].get("datetime", {}).get("value")


def test_now_is_the_real_time_in_india(monkeypatch):
    monkeypatch.delenv("GHA_TEST_NOW")
    assert abs(server.now() - datetime.now(server.IST).replace(tzinfo=None)) < timedelta(minutes=2)
    assert server.api_config()["today"][:10] == f"{datetime.now(server.IST):%Y-%m-%d}"


def test_the_hosted_site_ignores_the_test_date(monkeypatch):
    assert server.now() == datetime(2027, 1, 6, 10, 30)
    monkeypatch.setenv("VERCEL", "1")
    assert abs(server.now() - datetime.now(server.IST).replace(tzinfo=None)) < timedelta(minutes=2)


@pytest.mark.parametrize("today", [date(2026, 12, 22), date(2027, 1, 1), date(2027, 1, 6), date(2028, 2, 29)])
def test_samples_are_never_in_the_future(today):
    for name, s in demo.all_samples(today).items():
        paid = date.fromisoformat(demo.read_sms(s["sms"], s["bank"]).txn_datetime.value[:10])
        assert paid < today, name
        assert (today - paid).days <= 3 or name == "Before 2027", name
        assert name != "Before 2027" or paid < date(2027, 1, 1)


def test_today_and_yesterday():
    for said, value in [("today at 9 am", "2026-12-22T09:00"), ("yesterday at 7 pm", "2026-12-21T19:00"), ("kal 7 pm", "2026-12-21T19:00")]:
        assert when(talk("I lost money to a fake link", said)) == value


@pytest.mark.parametrize("lang,said,word", [("en", "today at 2 pm", "hasn't come yet"), ("hi", "आज 2 pm", "अभी आया नहीं")])
def test_a_time_later_today_is_asked_about(lang, said, word):
    r = talk("I lost money to a fake link", said, lang=lang)
    assert r["slot"] == "datetime" and word in r["reply"] and when(r) == "2026-12-22"
    assert "didn't catch" not in r["reply"]
    r = talk("I lost money to a fake link", said, "today at 9 am", lang=lang)
    assert when(r) == "2026-12-22T09:00" and r["slot"] != "datetime"
    assert when(talk("I lost money to a fake link", said, now=NOW.replace(hour=16), lang=lang)) == "2026-12-22T14:00"


def test_a_future_date_in_the_story_is_not_kept():
    r = talk("I paid 5000 on 10-01-2027 at 11:00 to a fake link")
    assert when(r) is None and r["slot"] == "datetime"


def test_it_stops_asking_after_three_tries():
    r = talk("I lost money to a fake link", *["today at 2 pm"] * 3)
    assert r["slot"] != "datetime"


def test_yesterday_keeps_its_meaning_after_midnight():
    r = talk("I lost money to a fake link", "yesterday at 7 pm", now=datetime(2026, 12, 23, 0, 5), at="2026-12-22T23:58")
    assert when(r) == "2026-12-21T19:00"
    for bad in ("2027-05-01T10:00", "nonsense", "2026-12-22T10:00:00+05:30"):  # a wrong time from the browser is ignored
        assert when(talk("I lost money to a fake link", "yesterday at 7 pm", at=bad)) == "2026-12-21T19:00"


def test_the_rules_follow_the_payment_date():
    assert "report_to_bank" in tracker.compute_deadlines(date(2026, 12, 31))
    assert "report_to_bank_and_ncrp" in tracker.compute_deadlines(date(2027, 1, 1))
