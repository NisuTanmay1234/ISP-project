"""Step 1 intake: reads answers, never invents, never keeps an OTP, asks again when unclear, sounds like a person."""
from datetime import datetime

import pytest

from agents.guidance import guidance
from agents.intake import intake

NOW = datetime(2027, 1, 6, 10, 30)


def talk(answers, lang="en"):
    msgs, r = [], intake.turn([], lang, NOW)
    for a in answers:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, lang, NOW)
        if r.get("redacted"):
            msgs[-1]["text"] = r["redacted"]  # the browser keeps only the hidden version
    return r


def val(r, k):
    return r["fields"].get(k, {}).get("value")


def test_full_conversation():
    r = talk(["A fake KYC caller made me pay", "yesterday at 11:05 am", "48,500", "UPI", "HDFC through Google Pay",
              "6338 2014 7755", "kyc.help@okaxis", "no", "the number was 9876543210", "Asha Verma"])
    assert r["done"]
    assert (val(r, "name"), val(r, "amount"), val(r, "datetime")) == ("Asha Verma", 48500, "2027-01-05T11:05")
    assert (val(r, "scam_type"), val(r, "bank"), val(r, "app"), val(r, "utr")) == ("Fake KYC call", "HDFC Bank", "Google Pay", "633820147755")
    assert val(r, "coerced") == "no" and r["fields"]["amount"]["status"] == "ok" and val(r, "payee") == "kyc.help@okaxis"
    assert "9876543210" in val(r, "story") and "phone" not in r["fields"]  # the scammer's number is not the person's phone


def test_questions_come_in_a_caring_order():
    order = []
    r = intake.turn([], "en", NOW)
    msgs = []
    for a in ["Someone cheated me", "today 9 am", "5000", "a payment link", "upi", "sbi", "no", "no", "no", "sms", "Ravi"]:
        order.append(r["slot"])
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, "en", NOW)
    assert order == ["story", "datetime", "amount", "scam_type", "payment", "bank", "utr", "payee", "coerced", "followup", "name"]
    assert r["done"]


def test_nothing_invented():
    r = talk(["Someone tricked me"])
    assert set(r["fields"]) == {"story"}  # no amount, date, bank or scam type made up
    assert not r["done"]


def test_a_greeting_is_not_the_story():
    r = talk(["Hello"])
    assert "story" not in r["fields"] and r["slot"] == "re:story" and "in your own words" in r["reply"]
    r = talk(["Hello", "I clicked a link and lost money"])
    assert val(r, "story") == "I clicked a link and lost money" and r["slot"] == "datetime"


def test_unclear_answer_is_asked_again_more_simply_then_left_for_review():
    r = talk(["It was a job offer", "skip", "a lot"])
    assert "didn't catch" in r["reply"] and "Roughly how much" in r["reply"]
    r = talk(["It was a job offer", "skip", "a lot", "the blue one"])
    assert "amount" not in r["fields"] and "review screen" in r["reply"] and "How did you pay" in r["reply"]
    assert "amount" not in talk(["It was a job offer", "skip", "not sure"])["fields"]  # "not sure" = not provided


def test_amounts_in_words_english_hindi_hinglish():
    assert intake._amount("twenty five thousand rupees", True) == 25000
    assert intake._amount("पच्चीस हज़ार", True) == 25000
    assert intake._amount("pachees hazaar", True) == 25000 and intake._amount("dedh lakh", True) == 150000
    assert intake._amount("saadhe teen lakh", True) == 350000 and intake._amount("a lakh", True) == 100000
    assert intake._amount("they took 5000", False) == 5000 and intake._amount("15000 chale gaye", False) == 15000
    assert intake._amount("how do I find it", True) is None and intake._amount("do you need it", True) is None
    assert intake._amount("pachees hazaar nahi", True) is None  # a correction, not the amount
    assert intake._amount("at 9 pm I paid", False) is None


def test_otp_is_hidden_but_the_story_is_kept():
    r = talk(["My OTP is 445566, the caller wanted it"])
    assert r["hide_last"] and "hidden that code" in r["reply"] and "445566" not in r["redacted"]
    assert "445566" not in str(r["fields"]) and val(r, "story").startswith("My OTP is ••••")
    r = talk(["A fake customer care person asked for my OTP and I gave it, 40000 went"])
    assert not r["hide_last"] and val(r, "amount") == 40000 and val(r, "scam_type") == "Fake customer care"
    assert intake.redact("my pin code is 380015") == ("my pin code is 380015", False)


def test_every_code_near_a_secret_word_is_hidden():
    """Issue #23/#24: a code is hidden wherever it sits in the message; "hidden" is said only if something was."""
    for said in ("OTP bataya 482913", "I told them the OTP, it was 482913", "मैंने ओटीपी बता दिया 482913",
                 "he asked my pin, I said 4821"):
        text, hidden = intake.redact(said)
        assert hidden and "482913" not in text and "4821" not in text and "••••" in text, said
        r = talk([said])
        assert r["hide_last"] and "hidden that code" in r["reply"] and "4821" not in str(r["fields"]) + r["redacted"]
    text, hidden = intake.redact("I lost ₹25000 on 5 Jan 2027 and told them the OTP, it was 482913. UTR 4128 0937 5521")
    assert hidden and text == "I lost ₹25000 on 5 Jan 2027 and told them the OTP, it was ••••. UTR 4128 0937 5521"
    assert intake.redact("I lost 25000 after they asked my OTP") == ("I lost 25000 after they asked my OTP", False)
    assert intake.redact("OTP bataya") == ("OTP bataya", False)  # no code: nothing hidden, nothing claimed
    r = talk(["They asked for my OTP but I did not tell them"])
    assert not r["hide_last"] and "hidden" not in r["reply"]


def test_account_numbers_are_masked_in_the_transcript_and_story():
    r = talk(["A fake KYC caller took 48500 from my account 50100123456789"])
    assert "50100123456789" not in r["redacted"] + str(r["fields"]) and "XXXX6789" in val(r, "story")
    assert not r["hide_last"]  # masked, but nothing secret was hidden
    r = talk(["A fake KYC caller made me pay", "yesterday at 11:05 am", "48,500", "UPI", "HDFC through Google Pay",
              "6338 2014 7755", "to account 123456789012345", "no"])  # read again from the masked transcript
    assert val(r, "payee") == "XXXX2345" and val(r, "utr") == "633820147755" and val(r, "amount") == 48500


def test_questions_are_answered_then_the_question_is_asked_again():
    r = talk(["Someone took money from my account", "will I get my money back?"])
    assert "can't promise" in r["reply"] and r["slot"] == "re:datetime" and "When did the money leave" in r["reply"]
    assert guidance.is_safe(r["reply"]) and "didn't catch" not in r["reply"]
    r = talk(["Someone took money from my account", "will I get my money back?", "hmm", "still no idea of the time"])
    assert "datetime" not in r["fields"]  # the question didn't use up one of the two tries: asked again, then skipped
    r = talk(["refund link", "yesterday 2 pm", "is the bank responsible?"])
    assert "5 calendar days" in r["reply"] and "RBI rule" in r["reply"]  # from rules/rulebook.json


def test_empathy_is_short_and_not_repeated():
    r = talk(["please help I am so scared, my whole salary is gone"])
    assert r["reply"].startswith("I'm really sorry") and "When did the money leave" in r["reply"]
    r = talk(["please help I am so scared, my whole salary is gone", "I'm so worried, it was today at 9"])
    assert "I'm really sorry" not in r["reply"] and "stressful" in r["reply"]


def test_details_said_in_passing_need_confirmation():
    r = talk(["I lost ₹25,000 from SBI yesterday around 3 pm through a refund link"])
    assert r["fields"]["amount"] == {"value": 25000, "status": "check"}
    assert val(r, "datetime") == "2027-01-05T15:00" and val(r, "scam_type") == "UPI / payment link"


def test_spoken_reply_sounds_natural():
    r = talk(["I lost ₹25,000 from SBI yesterday around 3 pm through a refund link"])
    assert "25,000 rupees" in r["speech"] and "a payment link" in r["speech"] and "3 PM" in r["speech"]
    assert "Noted:" not in r["speech"] and "₹" not in r["speech"] and "“" not in r["speech"]
    assert intake.spoken("UTR 633820147755, call 1930") == "U T R 6 3 3 8, 2 0 1 4, 7 7 5 5, call 1 9 3 0"


def test_hindi():
    r = talk(["नकली पुलिस वाले ने धमकी दी", "आज सुबह 9 बजे", "15000 रुपये"], "hi")
    assert val(r, "amount") == 15000 and val(r, "datetime") == "2027-01-06T09:00"
    assert "कैसे" in r["reply"] and "UPI" in r["reply"]  # next question in Hindi: how did the money go
    assert "15,000 रुपये" in r["speech"] and "₹" not in r["speech"]
    assert talk(["नकली लिंक"], "hi")["fields"].get("datetime") is None  # "नकली" is not "कल"


def test_no_utr_then_payee():
    r = talk(["refund link", "today 9 am", "500", "upi", "sbi", "no I don't have it"])
    assert r["fields"]["utr"]["none"] and "Where did the money go" in r["reply"]
    r = talk(["refund link", "today 9 am", "500", "upi", "sbi", "T2501061030123456789"])
    assert r["fields"]["utr"]["none"] and "T2501061030123456789" in val(r, "story")  # another kind of reference, kept


def test_local_ai_reads_unclear_answers_but_cannot_invent(monkeypatch):
    from agents.shared import llm
    monkeypatch.setattr(llm, "available", lambda *a, **k: True)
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


def test_everyday_replies_get_a_natural_answer_and_the_question_again():
    for hello in ["hi", "Hi.", "hi there", "namaste ji", "good evening", "हाय"]:
        r = talk([hello], "hi" if hello == "हाय" else "en")
        assert "story" not in r["fields"] and r["slot"] == "re:story", hello
        assert r["reply"].startswith(("Hello!", "नमस्ते!")), hello
    r = talk(["hey, how are you?"])
    assert "doing well" in r["reply"] and "That's a good question" not in r["reply"]
    assert "here with you" in talk(["can you hear me?"])["reply"]
    # mid-conversation: answered, the same question again, and no try used up
    base = ["I lost money on a refund link"]
    for said, expect in [("hi", "Hello!"), ("thanks", "welcome"), ("ok", "Okay."), ("wait a second", "take your time"),
                         ("sorry what?", "ask again"), ("can you repeat that?", "ask again"), ("bye", "come back")]:
        r = talk(base + [said])
        assert expect in r["reply"] and r["slot"] == "re:datetime" and "didn't catch" not in r["reply"], said
    r = talk(base + ["hi", "thanks", "ok", "hmm", "the blue one"])
    assert r["slot"] == "datetime" and "didn't catch" in r["reply"]  # only the unclear answer counts as a try
    assert talk(base + ["आप कैसे हैं?"], "hi")["reply"].startswith("मैं ठीक हूँ")


def test_hi_is_never_taken_as_a_name_or_an_answer():
    r = talk(["refund link", "today 9 am", "500", "upi", "sbi", "no", "no", "yes", "no", "hi"])
    assert "name" not in r["fields"] and r["slot"] == "re:name"
    r = talk(["refund link", "today 9 am", "500", "upi", "sbi", "no", "no", "yes", "no", "Ravi", "thank you"])
    assert val(r, "name") == "Ravi" and "welcome" in r["reply"] and "Review my details" in r["reply"]
    assert talk(["refund link", "today 9 am", "500", "upi", "sbi", "no", "no", "yes"])["fields"]["coerced"]["value"] == "yes"


def test_replies_flow_like_a_person_talking():
    answers = ["I clicked a refund link and lost 25,000 rupees from SBI", "yesterday 3 pm", "upi", "no", "no", "no", "whatsapp", "Ravi Kumar"]
    msgs, r, replies = [], intake.turn([], "en", NOW), []
    for a in answers:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, "en", NOW)
        replies.append(r["reply"])
    assert not any("Noted:" in x or "Amount lost:" in x for x in replies)  # sentences, not label lists
    assert "₹25,000, State Bank of India and a payment link" in replies[0]
    openings = [x.split(" ")[0] for x in replies[:3]]
    assert len(set(openings)) == 3  # the acknowledgement changes from turn to turn
    assert "\n\n" not in replies[1]  # "Okay, 5 Jan at 3 PM. And how did the money go…" is one paragraph
    assert replies[-1].startswith("Thank you, Ravi Kumar. That's all I need") and replies[-1].count("Thank you") == 1
    assert intake.spoken("sent to refund.help@ybl") == "sent to refund.help at ybl"


def test_amounts_as_speech_recognition_writes_them():
    assert intake._amount("the amount was 30 000 rupees", False) == 30000  # Chrome writes 30,000 as "30 000"
    assert intake._amount("1 50 000", True) == 150000 and intake._amount("It is 3 0 30 000", True) == 30000
    assert intake._amount("Rs 0", True) is None and intake._amount("0 rupees", False) is None  # zero is never an amount
    assert intake._utr("6338 2014 7755") == "633820147755"  # four-digit groups are still a UTR


def test_yes_i_have_it_asks_for_the_number_without_using_a_try():
    r = talk(["refund link", "today 9 am", "500", "upi", "sbi", "Yes I have it"])
    assert r["slot"] == "re:utr" and "read out or type the 12-digit number" in r["reply"] and "didn't catch" not in r["reply"]
    r = talk(["refund link", "today 9 am", "500", "upi", "sbi", "Yes I have it", "6338 2014 7755", "yes I know it"])
    assert val(r, "utr") == "633820147755" and r["slot"] == "re:payee" and "UPI ID, phone number" in r["reply"]


def test_clash_question_names_both_and_understands_the_second_one():
    base = ["fake KYC call", "today 9 am", "25000", "upi", "it was 30 000 rupees actually"]
    r = talk(base)
    assert r["slot"] == "clarify_amount" and "Which is right: ₹25,000 or ₹30,000" in r["reply"]
    assert val(talk(base + ["the second one"]), "amount") == 30000
    assert val(talk(base + ["the first one"]), "amount") == 25000


def test_other_speech_guesses_are_tried_when_the_first_makes_no_sense():
    msgs, r = [], intake.turn([], "en", NOW)
    for a in ["refund link", "today 9 am"]:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": a}]
        r = intake.turn(msgs, "en", NOW)
    msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]},
             {"role": "user", "text": "for tea thousand", "alts": ["40 thousand", "4 thousand"]}]
    r = intake.turn(msgs, "en", NOW)
    assert val(r, "amount") == 40000 and r["heard"] == "40 thousand"


def test_speech_is_made_readable_before_it_is_read():
    h = intake.hear
    assert h("my UTR is six three three eight two zero one four seven seven five five") == "my UTR is 633820147755"
    assert h("6 3 3 8 2 0 1 4 7 7 5 5") == "633820147755" and h("६३३८२०१४७७५५") == "633820147755"
    assert h("nine eight seven six double five four three two one") == "9876554321"
    assert h("h d f c bank") == "HDFC bank" and h("paid by you pee eye on phone pay") == "paid by UPI on PhonePe"
    assert h("yesterday at two pm") == "yesterday at 2 pm" and h("कल दो बजे") == "कल 2 बजे" and h("kal do baje") == "kal 2 baje"
    assert h("one question please") == "one question please" and h("I paid 25000 on 6 Jan 2027") == "I paid 25000 on 6 Jan 2027"
    assert intake.redact(h("the o t p was 4 4 5 5 6 6"))[0] == "the OTP was ••••"  # a spelled-out OTP is still hidden


def test_a_spoken_utr_and_time_in_words_are_understood():
    r = talk(["refund link", "yesterday at two pm", "500", "upi", "h d f c", "six three three eight two zero one four seven seven five five"])
    assert val(r, "datetime") == "2027-01-05T14:00" and val(r, "bank") == "HDFC Bank" and val(r, "utr") == "633820147755"


def _turns(answers):
    """Like talk(), but an answer given as ("text",) was said in the pause after the read-back."""
    msgs, r = [], intake.turn([], "en", NOW)
    for a in answers:
        m = {"role": "user", "text": a[0], "fix": True} if isinstance(a, tuple) else {"role": "user", "text": a}
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, m]
        r = intake.turn(msgs, "en", NOW)
    return r


def test_a_read_back_then_a_pause_lets_the_person_correct_it():
    r = _turns(["refund link", "yesterday 3 pm", "30000"])
    assert r["readback"] == "Understood: 30,000 rupees." and r["speech_rest"].startswith("Now, how did you pay")
    r = _turns(["refund link", "yesterday 3 pm", "30000", ("no it's 40,000",)])
    assert val(r, "amount") == 40000 and r["reply"].startswith("Thanks for correcting me.") and r["slot"] == "re:payment"
    r = _turns(["refund link", "yesterday 3 pm", "30000", "upi", ("no",)])
    assert r["slot"] == "fix_payment" and "What is the right payment method?" in r["reply"]
    r = _turns(["refund link", "yesterday 3 pm", "30000", "upi", ("no",), "card"])
    assert val(r, "payment") == "Debit or credit card" and r["slot"] == "bank"
    r = _turns(["refund link", "yesterday 3 pm", "30000", ("yes",)])
    assert val(r, "amount") == 30000 and r["slot"] == "re:payment" and "didn't catch" not in r["reply"]
    assert val(_turns(["refund link", "today 9 am", "25000", "no, it was 35000"]), "amount") == 35000  # typed works too
    assert _turns(["refund link", "today 9 am", "500", "upi", "sbi", "no"])["fields"]["utr"]["none"]  # "no" to the UTR is still "no UTR"


def test_short_questions_with_buttons_and_a_counter():
    r = talk(["refund link"])
    assert r["reply"].lower().endswith("when did the money leave? for example: today, 2 pm.") and r["choices"] == ["Just now", "Today", "Yesterday"]
    assert r["progress"]["n"] >= 2 and r["progress"]["of"] >= 10
    hi = talk(["मेरे साथ लिंक से धोखा हुआ", "आज सुबह 9 बजे", "5000 रुपये"], "hi")
    assert hi["choices"] == ["UPI", "कार्ड", "नेट बैंकिंग", "वॉलेट"] and "पेमेंट कैसे किया" in hi["reply"]
    for label in intake.CHOICES["scam_type"][0] + intake.CHOICES["scam_type"][1]:  # every scam button is understood
        assert talk(["something happened", "today 9 am", "500", label])["fields"]["scam_type"]["value"] in intake.demo.SCAM_TYPES, label
    assert "आख़िरी सवाल" in intake.Q["name"][1] and "मैं समझ नहीं पाई" in intake.RETRY[1]  # Lekha speaks as a woman


def test_lakh_plus_thousand_adds_up():
    # Found by the results report (#26): "1 lakh 20 thousand" was noted as ₹1,00,000.
    from agents.intake import intake as it
    cases = {"1 lakh 20 thousand": 120000, "2 lakh and 50 thousand": 250000, "1 lakh 20 thousand 500": 120500,
             "1 लाख 20 हजार": 120000, "1 lakh": 100000, "1.5 lakh": 150000, "3 lakh rupees on 5 jan": 300000,
             "1 lakh 20 thousand rupees, utr 412345678901": 120000}
    for text, want in cases.items():
        assert it._amount(text, True) == want, text


@pytest.mark.parametrize("said,rupees", [
    ("Rs 1 crore", 10_000_000), ("₹1.5 crore", 15_000_000), ("1 crore 20 lakh", 12_000_000), ("1 crore rupees", 10_000_000),
    ("1 करोड़", 10_000_000), ("2 करोड़ रुपये", 20_000_000), ("1 crore and 20 lakh 50 thousand", 12_050_000), ("3 crores", 30_000_000),
    ("Rs.2cr", 20_000_000), ("1 karod 5 lakh", 10_500_000), ("ek crore 20 lakh", 12_000_000), ("ek crore bees lakh", 12_000_000),
    ("1 crore twenty lakh", 12_000_000), ("1 crore 50 thousand", 10_050_000), ("एक करोड़ बीस लाख", 12_000_000),
    ("one lakh 20 thousand", 120_000), ("1 crore nahi, 5 lakh", 500_000), ("I lost 1 crore on 5 jan, utr 412345678901", 10_000_000),
    ("20 lakh", 2_000_000), ("dedh crore", 15_000_000), ("0.5 crore", 5_000_000), ("50 thousand", 50_000)])
def test_crore_amounts(said, rupees):
    """Issue #88: a digit before "crore" was read as rupees (Rs 1 crore became ₹1)."""
    assert intake._amount(said, False) == intake._amount(said, True) == rupees


def test_crore_needs_a_number():
    assert intake._amount("crore of thanks", True) is None and intake._amount("he said I won a crore", False) in (None, 10_000_000)


@pytest.mark.parametrize("said", [
    "A caller from 9876543210 said my account would be blocked and I paid 10000", "he called from 9876543210", "scammer's number 9876543210",
    "someone called my number from 9876543210", "the number was 9876543210", "I sent 5000 to 9876543210", "मुझे 9876543210 से कॉल आया",
    "my husband got a call from 9876543210"])
def test_the_scammers_number_is_not_saved_as_the_persons(said):
    """Issue #81."""
    r = intake.turn([{"role": "agent", "slot": "story", "text": ""}, {"role": "user", "text": said}], "en", NOW)
    assert "phone" not in r["fields"] and "your number" not in r["reply"]


@pytest.mark.parametrize("said", [
    "I lost 5000, my number is 9876543210", "my mobile number: +91 9876543210", "call me on 9876543210", "9876543210 is my number",
    "mera number 9876543210 hai", "मेरा नंबर 9876543210 है", "मेरा फ़ोन नंबर 9876543210", "मेरा मोबाइल 9876543210",
    "he called from 9123456780 and my phone number is 9876543210"])
def test_the_persons_own_number_is_kept(said):
    r = intake.turn([{"role": "agent", "slot": "story", "text": ""}, {"role": "user", "text": said}], "en", NOW)
    assert r["fields"]["phone"]["value"] == "9876543210"


def converse(*said, lang="en"):
    """The whole conversation, one answer after another; returns the last reply."""
    msgs, r = [], intake.turn([], lang, NOW)
    for text in said:
        msgs += [{"role": "agent", "slot": r["slot"], "text": r["reply"]}, {"role": "user", "text": text}]
        r = intake.turn(msgs, lang, NOW)
    return r


def test_a_useful_answer_to_another_question_is_not_a_miss():
    """Issue #82: "Okay, ₹25,000 and State Bank of India. Sorry, I didn't catch that…"."""
    start = "I clicked a fake link and lost money"
    r = converse(start, "25000 rupees from SBI")
    assert val(r, "amount") == 25000 and val(r, "bank") == "State Bank of India"
    assert not any(s[0] in r["reply"] for s in intake.RETRIES) and "When did the money leave" in r["reply"].replace("when", "When")
    assert r["slot"] == "re:datetime"  # not counted as a try
    r = converse(start, "hmm blue", "25000 rupees from SBI")  # the second unclear answer used to drop the question
    assert r["slot"] == "re:datetime" and intake.SKIPPED[0] not in r["reply"]
    assert val(converse(start, "25000 rupees from SBI", "yesterday at 3 pm"), "datetime") == "2027-01-05T15:00"
    assert "didn't catch" in converse(start, "blue sky")["reply"]  # a real miss still says so


def test_one_time_format_on_screen():
    """Issue #86: the chips said 15:00 and the reply 3 PM. Checked in the browser too (tests/e2e/intake_e2e.js)."""
    v = "2027-01-05T15:00"
    assert intake.show("datetime", v) == "5 Jan 2027, 3:00 PM" and intake.show("datetime", v, 1) == "5 जनवरी 2027, दोपहर 3:00 बजे"
    r = converse("I clicked a fake link and lost 5000 rupees", "yesterday at 3 pm")
    assert "5 Jan at 3:00 PM" in r["reply"] and "at 3 PM" in r["readback"]  # said aloud, "3 PM" is easier to hear


START = "I paid 25000 rupees by Google Pay from SBI yesterday at 2 pm to scam@ybl on a fake link"


@pytest.mark.parametrize("said,key,value", [
    ("It was 30000 not 25000", "amount", 30000), ("Wait, the amount was 30000", "amount", 30000), ("The bank was HDFC not SBI", "bank", "HDFC Bank"),
    ("Can I change the amount to 30000", "amount", 30000), ("not 25000, it was 30000", "amount", 30000), ("actually the amount was 30000", "amount", 30000),
    ("not SBI but HDFC", "bank", "HDFC Bank"), ("it wasn't SBI, it was HDFC", "bank", "HDFC Bank"), ("my bank is HDFC", "bank", "HDFC Bank"),
    ("25000 nahi, 30000 tha", "amount", 30000), ("30000 tha 25000 nahi", "amount", 30000), ("25000 नहीं, 30000 था", "amount", 30000),
    ("actually it was 30,000 rupees", "amount", 30000), ("wait, it was HDFC", "bank", "HDFC Bank"),
    ("SBI nahi HDFC", "bank", "HDFC Bank"), ("बैंक HDFC था", "bank", "HDFC Bank"), ("राशि 30000 थी", "amount", 30000), ("amount galat hai, 30000 tha", "amount", 30000),
    ("change the time to 5 pm", "datetime", "2027-01-05T17:00"), ("it was at 5 pm not 2 pm", "datetime", "2027-01-05T17:00"),
    ("the date was 4 jan at 2 pm", "datetime", "2027-01-04T14:00"), ("it was PhonePe not Google Pay", "app", "PhonePe"),
    ("I sent it to other@okaxis not scam@ybl", "payee", "other@okaxis")])
def test_corrections_to_any_detail(said, key, value):
    """Issue #87: only replies starting with "no/actually/sorry", about the last answer, were understood."""
    before = converse(START)
    r = converse(START, said)
    assert val(r, key) == value and r["fields"][key]["status"] == "ok", r["reply"]
    assert "Thanks for correcting me" in r["reply"] and not any(s[0] in r["reply"] for s in intake.RETRIES)
    assert r["slot"] == "re:" + before["slot"]  # and the same question again
    others = [k for k in ("amount", "bank", "datetime", "app", "payee") if k != key]
    assert all(val(r, k) == val(before, k) for k in others)
    late = converse(START, "no", "skip", said)  # two questions later
    assert val(late, key) == value


@pytest.mark.parametrize("said", [
    "It was 25000 not 30000", "is the amount 30000?", "he said the amount was 90000", "the bank was closed", "I did not pay by card",
    "the bank is not helping me", "HDFC bank called me", "I don't have it", "no", "the money is gone", "why was the amount 30000?",
    "the amount was 25000 and I also paid a 5000 fee"])
def test_things_that_are_not_corrections(said):
    a, b = converse(START), converse(START, said)
    for k in ("amount", "bank", "datetime", "app", "payment", "payee"):
        assert val(a, k) == val(b, k), k


def test_a_detail_said_to_be_wrong_is_asked_for():
    r = converse(START, "the amount is wrong")
    assert r["slot"] == "fix_amount" and "right amount" in r["reply"]
    assert val(converse(START, "the amount is wrong", "30000"), "amount") == 30000
    assert converse(START, "can I change the bank")["slot"] == "fix_bank"


def story(text, now=NOW):
    return intake.turn([{"role": "agent", "slot": "story", "text": ""}, {"role": "user", "text": text}], "en", now)


@pytest.mark.parametrize("said,bank,app", [
    ("मैंने एसबीआई से गूगल पे पर 5000 भेजे", "State Bank of India", "Google Pay"), ("मेरे एचडीएफसी खाते से पेटीएम से पैसे गए", "HDFC Bank", "Paytm"),
    ("आईसीआईसीआई बैंक से फोनपे से पैसे गए", "ICICI Bank", "PhonePe"), ("मेरे पीएनबी खाते से फ़ोन पे से 500 गए", "Punjab National Bank", "PhonePe"),
    ("मेरा खाता एसबीआई में है", "State Bank of India", None), ("25000 went from my State Bank account", "State Bank of India", None),
    ("उसने फोन पे बात की", None, None), ("मैंने एसबीआई के खाते में पैसे भेजे", None, None), ("I went to the bank", None, None),
    ("पुलिस स्टेट से हूँ बोला", None, None)])
def test_bank_and_app_names_in_hindi_script(said, bank, app):
    """Issue #78: details already given in the story were asked for again."""
    assert (val(story(said), "bank"), val(story(said), "app")) == (bank, app)


def test_one_sentence_with_everything_is_not_asked_again():
    r = story("I'm Ravi. I paid 5000 to ramesh.kumar on Google Pay, I don't have the UTR, nobody threatened me")
    assert (val(r, "name"), val(r, "payee"), val(r, "coerced"), val(r, "amount"), val(r, "app")) == ("Ravi", "ramesh.kumar", "no", 5000, "Google Pay")
    assert r["fields"]["utr"]["none"] and r["fields"]["name"]["status"] == "check"  # still confirmed on the review screen


@pytest.mark.parametrize("said,name", [
    ("My name is Ravi Kumar and I lost 5000", "Ravi Kumar"), ("mera naam Asha hai, paise gaye", "Asha"), ("मेरा नाम रवि कुमार है", "रवि कुमार"),
    ("I'm Asha, I lost money", "Asha"), ("I'm scared", None), ("I am Indian. I lost money", None), ("He said my name is Rakesh", None),
    ("my name is on the account", None), ("his name is Rakesh", None), ("I'm so worried", None), ("I am from Delhi", None)])
def test_a_name_is_only_the_persons_own(said, name):
    assert val(story(said), "name") == name


@pytest.mark.parametrize("said,payee", [
    ("I sent 5000 to Ramesh Kumar", "Ramesh Kumar"), ("I transferred money to 9876543210", "9876543210"), ("Ramesh ko 5000 bheje", "Ramesh"),
    ("paid 500 to a man named Suresh", "Suresh"), ("I paid to account number 50100123456789", "XXXX6789"), ("sent it to abc@ybl", "abc@ybl"),
    ("I went to the bank", None), ("I sent money to him", None), ("I paid 5000 to HDFC", None), ("I paid to Google Pay", None), ("I sent 500 to the scammer", None),
    ("I talked to Ramesh", None), ("He asked me to pay 5000 to get a refund", None), ("I paid 5000 to Police", None)])
def test_payee_is_only_taken_when_clearly_said(said, payee):
    assert val(story(said), "payee") == payee


@pytest.mark.parametrize("said,answer", [
    ("nobody threatened me", "no"), ("I was not threatened", "no"), ("किसी ने धमकाया नहीं", "no"), ("he threatened me", "yes"), ("उसने धमकी दी", "yes"),
    ("he did not threaten me at first, then he forced me", "yes"), ("I lost money", None)])
def test_not_threatened_is_a_no(said, answer):
    assert val(story(said), "coerced") == answer
    if answer:
        assert intake._coerced(said) == answer


@pytest.mark.parametrize("said,none", [
    ("I don't have the UTR", True), ("no UTR", True), ("UTR nahi hai", True), ("मेरे पास यूटीआर नहीं है", True), ("I have the UTR", False), ("I don't have the money", False)])
def test_no_utr_said_in_the_story(said, none):
    assert bool(story(said)["fields"].get("utr", {}).get("none")) == none


@pytest.mark.parametrize("said,day", [  # Wednesday, 6 January 2027
    ("last Monday", "2027-01-04"), ("on Tuesday", "2027-01-05"), ("last Wednesday", "2026-12-30"), ("pichle somvar", "2027-01-04"), ("सोमवार को", "2027-01-04"),
    ("on the 20th", "2026-12-20"), ("on the 5th", "2027-01-05"), ("20 tareekh", "2026-12-20"), ("5 तारीख को", "2027-01-05"), ("on the 31st", "2026-12-31"),
    ("3 days ago", "2027-01-03"), ("do din pehle", "2027-01-04"), ("a week ago", "2026-12-30"), ("last night", "2027-01-05"),
    ("my account will be blocked by Monday", None), ("next Monday", None), ("he called 20 times", None), ("somvar tak", None)])
def test_weekdays_and_day_numbers(said, day):
    value = intake._when(said, NOW)[0]
    assert value == day
    assert value is None or datetime.fromisoformat(value) <= NOW


def test_day_numbers_in_short_months():
    assert intake._when("on the 31st", datetime(2027, 3, 5, 10, 0))[0] == "2027-01-31"  # February has no 31st


def test_words_containing_other_are_not_the_answer_other():
    """"mother", "brother", "another" are not "Other" (payment method or scam type)."""
    r = talk(["I lost 25000 to a fake KYC call yesterday at 2pm from SBI", "my mother paid it for me, is that a problem?"])
    assert val(r, "payment") != "Other"
    r = talk(["I lost 25000 to a fake KYC call yesterday at 2pm from SBI", "other"])
    assert val(r, "payment") == "Other"
