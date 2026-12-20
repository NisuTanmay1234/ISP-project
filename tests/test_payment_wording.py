"""The documents name only the payment method the person confirmed (issue #14): never "through UPI" for a card or
net-banking payment, and no channel at all when it isn't known. The step-4 payee label says UPI ID, account or
mobile number, and the summary keeps a follow-up answer indented (#20). All data synthetic."""
import re
from datetime import datetime
from pathlib import Path

import pytest

import server
from agents.shared import demo
from agents.tracker import tracker

CASE = {
    "start": {"called_1930": True, "details_confirmed": True},
    "about": {"scam_type": "Fake KYC call", "when": "today", "coerced": "no", "name": "Test Person"},
    "proof": {"kind": "sample", "text": "sample"},
    "details": {"amount": "25000", "datetime": "2027-01-05T14:05", "bank": "State Bank of India",
                "utr": "412809375521", "payee": "refund.help@ybl", "unresolved": []},
    "ack": "31201260012345",
    "reviewed": {"ncrp_viewed": True, "letter_viewed": True, "confirmed": True},
}
DT = datetime(2027, 1, 5, 14, 5)


def case(payment="", payee="refund.help@ybl"):
    return {**CASE, "about": {**CASE["about"], "payment_method": payment}, "details": {**CASE["details"], "payee": payee}}


def every_text(view: dict, drafts: dict) -> str:
    fields = [v for k, v in drafts["ncrp_fields"].items() if k != "Sub-category"]  # a list to choose from, checked apart
    return "\n".join([drafts["bank_letter"], *fields,
                      *(x["text"] for lang in ("en", "hi") for x in drafts["call_script"][lang]),
                      view["letters"]["restoration"]["text"], view["letters"]["escalation"]["text"]])


@pytest.fixture
def cases_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(tracker, "CASES_DIR", tmp_path)
    return tmp_path


@pytest.mark.parametrize("payment, phrase, sub", [
    ("Debit or credit card", "through my debit or credit card", "Debit/credit card fraud / SIM swap fraud"),
    ("Net banking / IMPS / NEFT", "through net banking / IMPS / NEFT", "Internet banking related fraud"),
    ("Wallet", "through a wallet", "E-wallet related fraud"),
])
def test_a_non_upi_payment_is_never_called_upi(cases_dir, payment, phrase, sub):
    body = case(payment, "50100123456789")  # an account number, not a UPI ID
    drafts = server.api_drafts(body)
    view = server.api_create_case(body)
    text = every_text(view, drafts)
    assert not re.search(r"\bUPI\b", text), text
    assert f"₹25,000 was debited from my account {phrase} (UTR 412809375521)" in drafts["bank_letter"]
    assert f"State Bank of India account {phrase} on" in drafts["ncrp_fields"]["Description"]
    assert drafts["ncrp_fields"]["Sub-category"] == sub
    saved = next(cases_dir.glob("GH-*.json")).read_text(encoding="utf-8")
    assert f'"payment_method": "{payment}"' in saved


def test_upi_is_named_when_it_was_upi(cases_dir):
    for payment in ("UPI", ""):  # no answer, but a UPI ID payee: only UPI can pay a UPI ID
        drafts = server.api_drafts(case(payment))
        assert "debited from my account through UPI (UTR 412809375521)" in drafts["bank_letter"]
        assert "fraudulent UPI transaction" in drafts["bank_letter"]
        assert drafts["call_script"]["en"][1]["text"].startswith("It was a UPI transfer on 5 Jan 2027")
        assert drafts["ncrp_fields"]["Sub-category"] == "UPI related frauds"
    view = server.api_create_case(case("UPI"))
    assert "I reported a UPI fraud" in view["letters"]["restoration"]["text"]
    assert "fraudulent UPI debit" in view["letters"]["escalation"]["text"]


@pytest.mark.parametrize("payment", ["", "Other"])
def test_an_unknown_channel_names_none(cases_dir, payment):
    body = {**case(payment, "50100123456789"), "about": {**case(payment)["about"], "scam_type": "Other"}}
    drafts = server.api_drafts(body)
    view = server.api_create_case(body)
    assert not re.search(r"\bUPI\b", every_text(view, drafts))
    assert "₹25,000 was debited from my account (UTR 412809375521)" in drafts["bank_letter"]
    assert "Subject: Report of an unauthorised / fraudulent transaction of ₹25,000" in drafts["bank_letter"]
    assert drafts["call_script"]["en"][0]["text"].startswith("I want to report")
    assert any(x["text"].startswith("The money left my account on 5 Jan 2027") for x in drafts["call_script"]["en"])
    assert drafts["ncrp_fields"]["Sub-category"] == demo.NCRP_SUB_UNKNOWN


def test_payment_channel():
    assert demo.payment_channel("Debit or credit card", "x@ybl") == "Debit or credit card"  # the answer wins
    assert demo.payment_channel("", "refund.help@ybl") == "UPI"
    assert demo.payment_channel("", "50100123456789") == "" and demo.payment_channel("Other", "x@ybl") == ""


def test_ai_text_naming_upi_for_a_card_is_a_problem():
    texts = {"description": "I paid ₹25,000 by UPI.", "letter_summary": "I was tricked into paying ₹25,000."}
    assert server.wrong_channel(texts, "Debit or credit card") == [
        "AI description: names UPI, but the payment method is Debit or credit card"]
    assert server.wrong_channel(texts, "UPI") == []
    assert server.wrong_channel(texts, "not known", story="I paid ₹25,000 by UPI.") == []  # the person's own words


def test_web_payee_label_and_summary_indent():
    js = (Path(__file__).parents[1] / "web" / "app.js").read_text(encoding="utf-8")
    assert '"Paid to (UPI)"' not in js
    assert '"Paid to (UPI ID)"' in js and '"Paid to (account)"' in js and '"Paid to (mobile number)"' in js
    assert '.split("\\n").map((x) => "  " + x.trim())' in js  # every story line indented in the summary
