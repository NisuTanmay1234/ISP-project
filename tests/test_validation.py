"""Step gates: each screen's required information (agents/validation.py)."""

from datetime import date, datetime

from agents import validation

NOW = datetime(2027, 1, 6, 10, 30)
ABOUT = {"scam_type": "UPI / payment link", "when": "today", "coerced": "no"}
DETAILS = {"amount": "25,000", "datetime": "2027-01-05T14:05", "bank": "State Bank of India",
           "utr": "4128 0937 5521", "payee": "refund.help@ybl", "unresolved": []}


def test_step1_needs_the_1930_tick():
    assert validation.step1({})
    assert validation.step1({"called_1930": "yes"})  # only a real tick counts
    assert validation.step1({"called_1930": True})  # the details must be confirmed too
    assert validation.step1({"called_1930": True, "details_confirmed": True}) == {}


def test_step2_required_answers():
    assert validation.step2(ABOUT, NOW.date()) == {}
    assert set(validation.step2({}, NOW.date())) == {"scam_type", "when", "coerced"}
    assert "when_date" in validation.step2({**ABOUT, "when": "earlier"}, NOW.date())
    assert "when_date" in validation.step2({**ABOUT, "when": "earlier", "when_date": "2027-02-01"}, NOW.date())
    assert "phone" in validation.step2({**ABOUT, "phone": "12345"}, NOW.date())
    assert validation.step2({**ABOUT, "phone": "98765 43210", "name": "Sunita Sharma"}, NOW.date()) == {}


def test_step3_needs_some_proof():
    assert validation.step3({})
    assert validation.step3({"kind": "sms", "text": "  "})
    assert validation.step3({"kind": "image", "has_image": False})
    assert validation.step3({"kind": "sms", "text": "Rs 500 debited"}) == {}
    assert validation.step3({"kind": "manual"}) == {}


def test_step4_details():
    assert validation.step4(DETAILS, NOW) == {}
    assert "utr" in validation.step4({**DETAILS, "utr": "4128 0937 552"}, NOW)
    assert validation.step4({**DETAILS, "utr": "", "utr_missing": True}, NOW) == {}
    assert "datetime" in validation.step4({**DETAILS, "datetime": "2028-01-05T14:05"}, NOW)
    assert "amount" in validation.step4({**DETAILS, "amount": "0"}, NOW)
    assert "payee" in validation.step4({**DETAILS, "payee": ""}, NOW)
    assert "unresolved" in validation.step4({**DETAILS, "unresolved": ["utr"]}, NOW)


def test_step5_ack_number():
    assert validation.step5("")
    assert validation.step5("3120 1260 0123 4")
    assert validation.step5("3120 1260 0123 45") == {}


def test_step6_both_documents_read():
    assert set(validation.step6({})) == {"ncrp_viewed", "letter_viewed", "confirmed"}
    assert validation.step6({"ncrp_viewed": True, "letter_viewed": True}) == {"confirmed": validation.step6({})["confirmed"]}
    assert validation.step6({"ncrp_viewed": True, "letter_viewed": True, "confirmed": True}) == {}
