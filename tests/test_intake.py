"""Step 1 intake: reads answers, never invents, never keeps an OTP, asks again when unclear."""
from datetime import datetime

from agents import intake

NOW = datetime(2027, 1, 6, 10, 30)


def talk(answers, lang="en"):
    msgs, r = [], intake.turn([], lang, NOW)
    for a in answers:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, lang, NOW)
    return r


def val(r, k):
    return r["fields"].get(k, {}).get("value")


def test_full_conversation():
    r = talk(["A fake KYC caller made me pay", "Asha Verma", "48,500", "yesterday at 11:05 am", "UPI",
              "HDFC through Google Pay", "6338 2014 7755", "no"])
    assert r["done"]
    assert (val(r, "name"), val(r, "amount"), val(r, "datetime")) == ("Asha Verma", 48500, "2027-01-05T11:05")
    assert (val(r, "scam_type"), val(r, "bank"), val(r, "app"), val(r, "utr")) == ("Fake KYC call", "HDFC Bank", "Google Pay", "633820147755")
    assert val(r, "coerced") == "no" and r["fields"]["amount"]["status"] == "ok"


def test_nothing_invented():
    r = talk(["Someone tricked me"])
    assert set(r["fields"]) == {"story"}  # no amount, date, bank or scam type made up
    assert not r["done"]


def test_unclear_answer_is_asked_again_then_left_for_review():
    r = talk(["It was a job offer", "skip", "a lot"])
    assert "didn't catch" in r["reply"] and "How much" in r["reply"]
    r = talk(["It was a job offer", "skip", "a lot", "hmm"])
    assert "amount" not in r["fields"] and "When did the money leave" in r["reply"]
    assert "amount" not in talk(["It was a job offer", "skip", "not sure"])["fields"]  # "not sure" = not provided


def test_otp_is_never_kept():
    r = talk(["My OTP is 445566, the caller wanted it"])
    assert r["hide_last"] and "don't share an OTP" in r["reply"]
    assert "story" not in r["fields"] and "445566" not in str(r["fields"])


def test_details_said_in_passing_need_confirmation():
    r = talk(["I lost ₹25,000 from SBI yesterday around 3 pm through a refund link"])
    assert r["fields"]["amount"] == {"value": 25000, "status": "check"}
    assert val(r, "datetime") == "2027-01-05T15:00" and val(r, "scam_type") == "UPI / payment link"


def test_hindi():
    r = talk(["नकली पुलिस वाले ने धमकी दी", "मेरा नाम सीता है", "15000 रुपये", "आज सुबह 9 बजे"], "hi")
    assert val(r, "name") == "सीता" and val(r, "amount") == 15000 and val(r, "datetime") == "2027-01-06T09:00"
    assert "datetime" in r["fields"] and "पेमेंट" in r["reply"]  # next question in Hindi
    assert talk(["नकली लिंक"], "hi")["fields"].get("datetime") is None  # "नकली" is not "कल"


def test_no_utr():
    r = talk(["refund link", "skip", "500", "today 2 pm", "upi", "sbi", "no I don't have it"])
    assert r["fields"]["utr"]["none"] and "coerced" in r["reply"] or "threatened" in r["reply"]


def test_local_ai_reads_unclear_answers_but_cannot_invent(monkeypatch):
    from agents import llm
    monkeypatch.setattr(llm, "available", lambda: True)
    replies = iter([{"value": "Ramesh Gupta"}, {"value": "90000"}])
    monkeypatch.setattr(llm, "json_reply", lambda *a, **k: next(replies))
    msgs = [{"role": "agent", "slot": "name", "text": "?"}, {"role": "user", "text": "uh well people call me Ramesh Gupta usually"}]
    r = intake.turn(msgs, "en", NOW)
    assert r["fields"]["name"] == {"value": "Ramesh Gupta", "status": "check"} and r["ai"] == "Ramesh Gupta"
    msgs += [{"role": "agent", "slot": "amount", "text": "?"}, {"role": "user", "text": "it was a big amount honestly"}]
    msgs[1]["ai"] = r["ai"]  # the browser keeps the AI's reading with the message
    r = intake.turn(msgs, "en", NOW)
    assert "amount" not in r["fields"]  # 90000 was never said, so it is not kept
    assert r["fields"]["name"]["value"] == "Ramesh Gupta"  # earlier reading kept without asking the AI again


def test_skip_is_never_taken_as_an_answer():
    r = talk(["It was a job offer", "skip", "not sure", "skip"])
    assert "name" not in r["fields"] and "amount" not in r["fields"]
