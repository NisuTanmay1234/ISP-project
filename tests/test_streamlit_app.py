"""The Streamlit demo app (app.py), walked from the first screen to the saved case with a sample case."""

import re
from datetime import date, time
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from agents.guidance import guidance  # noqa: E402
from agents.tracker import tracker  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "app.py")
SECRET = re.compile(r"\b(otp|pin|cvv|password|fee)\b", re.I)


def texts(at: AppTest) -> list[str]:
    out = []
    for kind in ("markdown", "caption", "info", "success", "warning", "error", "code", "header", "subheader", "title"):
        out += [str(e.value) for e in getattr(at, kind)]
    for e in at.expander:
        out.append(str(e.label))
    return out


def no_secret_requests(at: AppTest) -> None:
    """Nothing asks for an OTP, PIN or fee: no input is labelled with one, and every sentence that
    mentions one is a warning ("we never ask…"), as the guidance safety check defines it."""
    for kind in ("text_input", "text_area", "number_input"):
        for w in getattr(at, kind):
            assert not SECRET.search(str(w.label)), w.label
    for t in texts(at):  # letters are in the victim's own voice ("I have reported it"), so no CLAIM check
        for sentence in re.split(r"(?<=[.?!।])\s+|\n+", t):
            asks = re.search(guidance.ASK_SECRET, sentence, re.I) and not re.search(guidance.WARNS, sentence, re.I)
            assert not asks, sentence
            assert not re.search(guidance.PROMISE, sentence, re.I), sentence
        assert not re.search(r"\b(pay|send)\b[^.]{0,30}\bfee\b", t, re.I) or re.search(r"\bnever\b|don'?t", t, re.I), t


def click(at: AppTest, key: str) -> AppTest:
    at.button(key=key).click().run()
    assert not at.exception, at.exception
    return at


@pytest.fixture
def at(tmp_path, monkeypatch):
    monkeypatch.setattr(tracker, "CASES_DIR", tmp_path)  # saved cases go to a temporary folder
    monkeypatch.delenv("GHA_REAL_CLOCK", raising=False)
    app = AppTest.from_file(APP, default_timeout=60)
    app.run()
    assert not app.exception, app.exception
    return app


def test_first_screen(at):
    body = " ".join(texts(at))
    assert "1930" in body
    assert "never ask for your OTP" in body
    assert "coming in a later version" not in body and "not yet verified" not in body
    no_secret_requests(at)


def test_sample_case_end_to_end(at, tmp_path):
    click(at, "start")
    at.selectbox(key="scam_type").select("UPI / payment link")
    at.radio(key="when").set_value("earlier")
    at.run()
    at.date_input(key="when_date").set_value("2027-01-05")
    at.radio(key="coerced").set_value("no")
    at.text_input(key="name").input("Sunita Sharma")
    click(at, "next1")
    assert "Add proof" in at.header[0].value

    at.radio(key="sample").set_value("UPI payment link")
    click(at, "use_sample")
    assert at.header[0].value == "Is this right?"
    assert at.text_input(key="amount").value == "25000"

    click(at, "confirm")  # not ticked "I have checked every detail": the gate stops it
    assert at.header[0].value == "Is this right?" and at.error
    at.checkbox(key="checked_all").check()
    click(at, "confirm")
    body = " ".join(texts(at))
    assert "Report it" in body
    assert "₹25,000" in body and "4128 0937 5521" in body  # the confirmed amount and UTR in the call script
    no_secret_requests(at)

    at.text_input(key="ack_in").input("1234")
    click(at, "next4")
    assert at.error  # a wrong acknowledgement number is not accepted
    at.text_input(key="ack_in").input("3120 1260 0123 45")
    click(at, "next4")
    body = " ".join(texts(at))
    assert "Your documents" in body and "31201260012345" in body
    no_secret_requests(at)

    click(at, "save_case")  # "I have read both" not ticked
    assert at.error and "Your documents" in at.header[0].value
    at.checkbox(key="reviewed").check()
    click(at, "save_case")
    body = " ".join(texts(at))
    assert at.header[0].value == "Your case"
    assert "Report to SBI" in body and "SBI must resolve" in body  # deadlines
    assert "Restoration claim" in body and "Escalation letter" in body
    assert "Station House Officer" in body and "Principal Nodal Officer" in body  # both letters' text
    assert "RBI/2026-27/167" in body
    no_secret_requests(at)
    assert len(list(tmp_path.glob("GH-*.json"))) == 1  # the case was saved

    at.radio(key="outcome").set_value("reported_to_bank")
    at.date_input(key="bank_on").set_value("2027-01-06")
    click(at, "save_update")
    body = " ".join(texts(at))
    assert "Done on 06 Jan" in body and "Reported to the bank on 06 Jan 2027" in body


def walk_to_call_script(at: AppTest, sample: str) -> None:
    click(at, "start")
    at.selectbox(key="scam_type").select("Other")
    at.radio(key="when").set_value("today")
    at.radio(key="coerced").set_value("not_sure")
    click(at, "next1")
    at.radio(key="sample").set_value(sample)
    click(at, "use_sample")
    if sample == "Missing UTR":
        at.checkbox(key="utr_missing").check().run()
    at.checkbox(key="checked_all").check()
    click(at, "confirm")


@pytest.mark.parametrize("sample", ["Forced to pay", "Before 2027", "Missing UTR", "Scam sign", "Hindi SMS"])
def test_other_samples_reach_the_call_script(at, sample):
    walk_to_call_script(at, sample)
    body = " ".join(texts(at))
    assert "If you call 1930, say this" in body, body[:500]
    if sample == "Forced to pay":
        assert "forced to pay, so this is urgent" in body
    if sample == "Missing UTR":
        assert "I don't have the UTR yet" in body
    no_secret_requests(at)


def test_saved_case_opens_again(at):
    walk_to_call_script(at, "Before 2027")
    click(at, "next4")
    at.checkbox(key="reviewed").check()
    click(at, "save_case")
    case_id = re.search(r"GH-\d{4}-[A-Z0-9]{4}", " ".join(texts(at))).group(0)
    assert "RBI 5-day and 45-day rules don't apply" in " ".join(texts(at))

    again = AppTest.from_file(APP, default_timeout=60)
    again.run()
    again.text_input(key="open_id").input(case_id)
    click(again, "open_case")
    assert again.header[0].value == "Your case" and case_id in " ".join(texts(again))


def test_typed_details(at):
    click(at, "start")
    at.selectbox(key="scam_type").select("Fake customer care")
    at.radio(key="when").set_value("just_now")
    at.radio(key="coerced").set_value("no")
    click(at, "next1")
    click(at, "manual")
    at.text_input(key="amount").input("7,500")
    at.date_input(key="txn_date").set_value(date(2027, 1, 6))
    at.time_input(key="txn_time").set_value(time(9, 45))
    at.selectbox(key="bank").select("Canara Bank")
    at.text_input(key="utr").input("6012 3456 7890")
    at.text_input(key="payee").input("care.desk@okicici")
    at.checkbox(key="checked_all").check()
    click(at, "confirm")
    body = " ".join(texts(at))
    assert "₹7,500" in body and "6012 3456 7890" in body and "Canara Bank" in body


def test_new_proof_replaces_old_details(at):
    walk_to_call_script(at, "Forced to pay")
    click(at, "back4")
    click(at, "back3")
    at.radio(key="sample").set_value("Job scam")
    click(at, "use_sample")
    assert at.text_input(key="amount").value == "120000"


def test_call_companion_and_officer_notes_masked(at, tmp_path):
    """Call companion (#50) in the Streamlit app: the five details to tick, and the officer's notes saved
    masked by the server (phone and account numbers to the last 4 digits) and shown on the case screen."""
    walk_to_call_script(at, "UPI payment link")
    labels = [str(c.label) for c in at.checkbox if str(c.key).startswith("said_")]
    assert len(labels) == 5 and any("4128 0937 5521" in x for x in labels)
    at.text_area(key="officer_in").input("Call back 9876543210, bring statement of account 50100123456789.")
    click(at, "next4")
    at.checkbox(key="reviewed").check()
    click(at, "save_case")
    assert at.header[0].value == "Your case"
    shown = " ".join(str(t.value) for t in at.text)
    assert "XXXX3210" in shown and "XXXX6789" in shown
    assert "9876543210" not in shown and "50100123456789" not in shown
    saved = next(tmp_path.glob("GH-*.json")).read_text(encoding="utf-8")
    assert "9876543210" not in saved and "50100123456789" not in saved


def test_card_payment_letter_date_format_and_summary(at):
    """The confirmed payment method reaches the letter (no "through UPI" for a card, #14), the call companion
    shows the date as the web app does (6 Jan 2027, 10:15), and the story's follow-up line stays indented."""
    click(at, "start")
    at.selectbox(key="scam_type").select("Other")
    at.radio(key="when").set_value("today")
    at.radio(key="coerced").set_value("not_sure")
    at.selectbox(key="payment_method").select("Debit or credit card")
    click(at, "next1")
    at.radio(key="sample").set_value("UPI payment link")
    click(at, "use_sample")
    at.checkbox(key="checked_all").check()
    click(at, "confirm")
    labels = [str(c.label) for c in at.checkbox if str(c.key).startswith("said_")]
    when = next(x for x in labels if x.startswith("**Date & time**"))
    assert re.search(r"· \d{1,2} [A-Z][a-z]{2} \d{4}, \d{2}:\d{2}$", when) and not re.search(r"\d{4}-\d{2}-\d{2}", when), when
    body = " ".join(texts(at))
    assert "It was a card payment on" in body and "UPI transfer" not in body
    click(at, "next4")
    letter = " ".join(str(c.value) for c in at.code)
    assert "through my debit or credit card" in letter and "through UPI" not in letter and "UPI transaction" not in letter


def _app_functions(names, **env):
    """Functions from app.py, run against stand-ins (app.py is a Streamlit script, not a module)."""
    import ast
    src = Path(APP).read_text(encoding="utf-8")
    tree = ast.parse(src)
    code = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], type_ignores=[])
    ns = dict(env)
    exec(compile(code, APP, "exec"), ns)
    return ns


def test_summary_indents_the_follow_up_line():
    import server
    from types import SimpleNamespace
    from agents.shared import validation
    ss = SimpleNamespace(about={"name": "", "phone": "", "story": "A caller said my KYC would expire.\nThey called from a private number."})
    ns = _app_functions({"summary_text", "human_dt"}, ss=ss, server=server, validation=validation)
    view = {"case_id": "GH-TEST", "pill": {"text": "Reported"}, "ack": "", "summary": {}, "deadlines": [],
            "next_check_label": "Fri, 08 Jan"}
    lines = ns["summary_text"](view).split("\n")
    i = lines.index("WHAT HAPPENED")
    assert lines[i + 1] == "  A caller said my KYC would expire." and lines[i + 2] == "  They called from a private number."
    assert ns["human_dt"]("2027-01-06T10:15") == "6 Jan 2027, 10:15"
