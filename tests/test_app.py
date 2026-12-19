from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def start():
    at = AppTest.from_file(APP, default_timeout=10).run()
    at.button(key="start").click().run()
    return at


def to_script(at, utr="412345678901"):
    at.number_input(key="loss_amount").set_value(45000).run()
    at.button(key="next2").click().run()
    at.button(key="next3").click().run()
    at.text_input(key="f_utr").set_value(utr)
    at.text_input(key="f_bank").set_value("SBI")
    at.text_input(key="f_payee").set_value("kyc.update@ybl").run()
    at.button(key="next4").click().run()
    return at


def page_text(at):
    return " ".join(m.value for m in at.markdown) + " ".join(str(e.value) for e in at.info)


def test_first_screen_says_call_1930_and_never_asks_secrets():
    at = AppTest.from_file(APP).run()
    assert "Call 1930 now" in at.title[0].value
    assert any("never ask for your OTP, PIN" in c.value for c in at.caption)


def test_call_script_uses_confirmed_details():
    at = to_script(start())
    text = page_text(at)
    assert "₹45,000" in text and "4123 4567 8901" in text and "SBI" in text and "kyc.update@ybl" in text
    assert "recover" not in text.lower()


def test_call_script_in_hindi():
    at = start()
    at.radio(key="lang").set_value("hi").run()
    at = to_script(at)
    text = page_text(at)
    assert "शिकायत" in text and "4123 4567 8901" in text
    assert "बजे" in text and not any(m in text for m in ("Jan", "Dec", " PM", " AM"))


def test_script_needs_amount_utr_and_time():
    at = start()
    at.number_input(key="loss_amount").set_value(500).run()
    at.button(key="next2").click().run()
    at.button(key="next3").click().run()
    assert at.button(key="next4").disabled


def test_answers_survive_going_back():
    at = to_script(start())
    at.button(key="back5").click().run()
    assert at.text_input(key="f_utr").value == "412345678901"


def test_ack_number_check():
    at = to_script(start())
    at.text_input(key="ack").set_value("31234567890123").run()
    assert at.success
    at.text_input(key="ack").set_value("21234567890123").run()
    assert at.warning and not at.success
    at.text_input(key="ack").set_value("12345").run()
    assert at.error


def test_no_field_asks_for_otp_pin_or_password():
    at = to_script(start())
    labels = [w.label.lower() for w in list(at.text_input) + list(at.text_area)]
    assert labels and not any(word in label for label in labels for word in ("otp", "pin", "password", "fee"))


def test_large_amount_uses_indian_grouping():
    at = start()
    at.number_input(key="loss_amount").set_value(125000).run()
    at.button(key="next2").click().run()
    at.button(key="next3").click().run()
    at.text_input(key="f_utr").set_value("412345678901").run()
    at.button(key="next4").click().run()
    assert "₹1,25,000" in page_text(at)


AUTH = {"redirect_uri": "http://localhost:8501/oauth2callback", "cookie_secret": "x" * 32, "client_id": "id",
        "client_secret": "secret", "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration"}


def test_sign_in_never_blocks_the_1930_call():
    at = AppTest.from_file(APP)
    at.secrets["auth"] = AUTH
    at.run()
    assert "Call 1930 now" in at.title[0].value
    assert at.button(key="signin")
    assert not any(b.key == "start" for b in at.button)  # later screens wait for sign-in
