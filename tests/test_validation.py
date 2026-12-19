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
    assert validation.step1({"called_1930": True}) == {}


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


# ---------- the voice intake bot (ADR 014): its answers are proposals until the victim confirms them ----------

BOT = {"proposed": ["amount", "datetime", "scam_type", "coerced"], "confirmed": []}


def test_step3_intake_counts_only_with_proposals():
    assert validation.step3({"kind": "intake"})
    assert validation.step3({"kind": "intake"}, {"proposed": []})
    assert validation.step3({"kind": "intake"}, {"proposed": ["otp"]})  # not a row the bot can fill
    assert validation.step3({"kind": "intake"}, BOT) == {}


def test_step4_bot_proposals_cannot_pass_unconfirmed():
    # The values themselves are valid, but nothing the bot proposed has been confirmed: the gate stays shut.
    assert "intake" in validation.step4(DETAILS, NOW, BOT)
    assert "intake" in validation.step4(DETAILS, NOW, {**BOT, "confirmed": ["amount", "datetime", "scam_type"]})
    assert "intake" in validation.step4(DETAILS, NOW, {**BOT, "confirmed": "amount datetime scam_type coerced"})
    assert "intake" in validation.step4(DETAILS, NOW, {"proposed": ["amount", "whatever"], "confirmed": ["amount", "whatever"]})
    assert validation.step4(DETAILS, NOW, {**BOT, "confirmed": list(BOT["proposed"])}) == {}
    # Confirming doesn't excuse a wrong value: the normal checks still apply.
    assert "utr" in validation.step4({**DETAILS, "utr": "4128"}, NOW, {**BOT, "confirmed": BOT["proposed"]})


def test_step2_method_is_optional_but_checked():
    assert validation.step2({**ABOUT, "method": "qr"}, NOW.date()) == {}
    assert "method" in validation.step2({**ABOUT, "method": "otp"}, NOW.date())
