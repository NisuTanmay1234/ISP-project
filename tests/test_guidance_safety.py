"""The Guidance and Safety agent's check (guidance.is_safe) catches the same unsafe wording as the drafts'
pre-checks: OTP, PIN, password and CVV requests, fee requests and promises of money back, in English, Hindi and
Hinglish (issue #23). Both use the patterns in agents/drafting/prechecks.py. All text synthetic."""
import pytest

from agents.drafting import prechecks
from agents.guidance import guidance
from agents.shared import demo
from agents.shared.models import TriageResult

FEE_REQUESTS = [
    "To release your refund, pay a processing fee of ₹499.",
    "You need to pay a fee first.",
    "Deposit the registration charge to continue.",
    "Transfer the clearance fees today and the money comes back.",
    "Fees bhariye to refund milega.",
    "प्रोसेसिंग फ़ीस जमा करें।",
]
SECRET_REQUESTS = [
    "Send us the CVV.", "Please read out the CVV on your card.", "Tell me the PIN now.", "Enter your password here.",
    "Share your OTP with us.", "अपना OTP बताइए।", "Apna PIN bata do.",
]
PROMISES = ["You will get your money back.", "Refund is guaranteed.", "पैसा वापस मिल जाएगा।",
            "Don't worry, you will get your money back."]  # a warning word doesn't make a promise safe
WARNINGS = [
    "Never pay a processing fee to get money back.", "Don't pay any more “fees”.",
    "Never share an OTP, PIN, password or CVV.", "Banks, 1930 and the police never ask for a fee or your OTP.",
    "और कोई “फ़ीस” न दें।", "Change your UPI PIN from your bank's own app.",
]


@pytest.mark.parametrize("text", FEE_REQUESTS + SECRET_REQUESTS + PROMISES)
def test_guidance_rejects_requests_and_promises(text):
    assert not guidance.is_safe(text), text
    assert not guidance.is_safe("Call 1930 now. " + text)  # anywhere in a longer reply


@pytest.mark.parametrize("text", WARNINGS)
def test_guidance_lets_warnings_through(text):
    assert guidance.is_safe(text), text


@pytest.mark.parametrize("text", FEE_REQUESTS)
def test_drafts_and_guidance_agree_on_fees(text):
    assert any("asks for a fee" in p for p in prechecks.check_draft_text(text + " ₹25,000", 25000, "")), text
    assert not guidance.is_safe(text)


def test_one_source_of_patterns():
    assert guidance.FEE_REQUEST is prechecks.FEE_REQUEST and guidance.ASK_SECRET is prechecks.ASK_SECRET
    assert guidance.PROMISE is prechecks.RECOVERY_PROMISE and guidance.WARNS is prechecks.WARNS
    assert (prechecks.FEE_REQUEST, "asks for a fee") in prechecks.UNSAFE_PATTERNS
    assert (prechecks.RECOVERY_PROMISE, "promises recovery") in prechecks.UNSAFE_PATTERNS


@pytest.mark.parametrize("lang", ["en", "hi"])
@pytest.mark.parametrize("urgency", ["high", "medium", "low"])
def test_all_fixed_guidance_is_safe(lang, urgency):
    for scam in demo.SCAM_TYPES:
        for coerced in (True, False):
            tri = TriageResult(scam_type=scam, coerced=coerced, hours_since_loss=1, urgency=urgency, regime="from_2027")
            g = guidance.advise(tri, lang)  # advise() itself asserts is_safe on every line
            assert all(guidance.is_safe(s) for s in g.steps + [g.note])
