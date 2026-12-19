"""Golden Hour Assistant: the case flow, screen by screen (issue #20).

Run: streamlit run app.py
"""

import html
import re
from datetime import date, datetime, time

import streamlit as st

STEPS = 7

T = {
    "en": {
        "title": "Golden Hour Assistant",
        "step": "Step {n} of 7",
        "never": "We never ask for your OTP, PIN, passwords or any fee.",
        "back": "Back",
        "next": "Next",
        "s1_head": "Call 1930 now",
        "s1_why": "1930 is the national cyber-fraud helpline. Calling fast gives the police the best chance to put a hold on the money before it moves on.",
        "s1_call": "Call 1930 now",
        "s1_blame": "This happens to careful people. Speed matters more than blame.",
        "s1_start": "Help me prepare for the call",
        "s2_head": "What happened?",
        "s2_date": "When did the money leave your account? (date)",
        "s2_time": "Time (roughly)",
        "s2_amount": "How much money was taken? (₹)",
        "s2_how": "How was the money sent?",
        "s2_how_opts": ["UPI app", "QR code", "Bank transfer", "Other / not sure"],
        "s3_head": "Your evidence",
        "s3_help": "Upload a screenshot of the payment, or paste the bank SMS. Either is enough.",
        "s3_upload": "Payment screenshot",
        "s3_sms": "Or paste the bank SMS",
        "s3_skip": "If you have neither, press Next and type the details yourself.",
        "s4_head": "Check the details",
        "s4_help": "Check each detail against your screenshot or SMS. Fix anything that is wrong.",
        "s4_evidence": "Your evidence",
        "s4_none": "No screenshot or SMS added.",
        "s4_utr": "UTR / transaction ID (usually 12 digits)",
        "s4_amount": "Amount (₹)",
        "s4_when": "Date and time",
        "s4_bank": "Your bank (optional)",
        "s4_payee": "UPI ID or account the money went to (optional)",
        "s4_need": "Amount, UTR and date/time are needed for the 1930 call.",
        "s4_utr_warn": "A UTR is usually 12 digits. Check it again, or continue if your app shows a different ID.",
        "s5_head": "Your 1930 call script",
        "s5_help": "Call 1930 and read this out. Tick each detail as you say it.",
        "s5_script": (
            "Hello, I want to report a UPI fraud. "
            "I lost ₹{amount} on {when}. "
            "The UTR or transaction ID is {utr}. "
            "{route}"
            "Please register my complaint and put a hold on the money. "
            "Please give me the acknowledgement number."
        ),
        "s5_route": "The money went from my {bank} account to {payee}. ",
        "s5_route_bank": "The money went from my {bank} account. ",
        "s5_route_payee": "The money went to {payee}. ",
        "s5_ticks": "Tick as you say each one",
        "tick_amount": "Amount",
        "tick_when": "Date and time",
        "tick_utr": "UTR / transaction ID",
        "tick_bank": "Your bank",
        "tick_payee": "Where the money went",
        "s5_after": "After the call",
        "s5_ack": "Acknowledgement number from the SMS (14 digits)",
        "s5_ack_ok": "Saved. Keep this number: you will need it for every next step.",
        "s5_ack_ncrp": "That looks like a cybercrime.gov.in complaint number (starts with 2). The number from a 1930 call starts with 3.",
        "s5_ack_bad": "The 1930 acknowledgement number has 14 digits and starts with 3. Check the SMS again.",
        "s5_notes": "What did the officer tell you to do?",
        "s6_head": "Your documents",
        "s6_wait": "Your complaint fields and bank letter will appear here once they are written and checked. This part is not ready yet.",
        "s7_head": "Your case",
        "s7_wait": "Deadlines and reminders will appear here. This part is not ready yet.",
        "s7_ack": "Acknowledgement number",
        "s7_notes": "What the officer told you",
        "s7_none": "Not added yet",
        "signin_why": "Sign in to prepare your call script and keep your case. You can call 1930 without signing in.",
        "signin": "Sign in with Google",
        "signed_in": "Signed in as {name}",
        "signout": "Sign out",
    },
    "hi": {
        "title": "गोल्डन आवर असिस्टेंट",
        "step": "चरण {n} / 7",
        "never": "हम कभी भी आपका OTP, PIN, पासवर्ड या कोई फ़ीस नहीं माँगते।",
        "back": "पीछे",
        "next": "आगे",
        "s1_head": "अभी 1930 पर कॉल करें",
        "s1_why": "1930 राष्ट्रीय साइबर धोखाधड़ी हेल्पलाइन है। जल्दी कॉल करने से पुलिस को पैसे आगे जाने से पहले उस पर रोक लगवाने का सबसे अच्छा मौका मिलता है।",
        "s1_call": "अभी 1930 पर कॉल करें",
        "s1_blame": "ऐसा सावधान लोगों के साथ भी होता है। दोष से ज़्यादा ज़रूरी है जल्दी करना।",
        "s1_start": "कॉल की तैयारी में मदद करें",
        "s2_head": "क्या हुआ?",
        "s2_date": "पैसा आपके खाते से कब गया? (तारीख)",
        "s2_time": "समय (लगभग)",
        "s2_amount": "कितना पैसा गया? (₹)",
        "s2_how": "पैसा कैसे भेजा गया?",
        "s2_how_opts": ["UPI ऐप", "QR कोड", "बैंक ट्रांसफ़र", "अन्य / पता नहीं"],
        "s3_head": "आपका सबूत",
        "s3_help": "भुगतान का स्क्रीनशॉट अपलोड करें, या बैंक का SMS पेस्ट करें। कोई एक काफ़ी है।",
        "s3_upload": "भुगतान का स्क्रीनशॉट",
        "s3_sms": "या बैंक का SMS पेस्ट करें",
        "s3_skip": "अगर दोनों नहीं हैं, तो 'आगे' दबाएँ और जानकारी खुद लिखें।",
        "s4_head": "जानकारी जाँचें",
        "s4_help": "हर जानकारी को अपने स्क्रीनशॉट या SMS से मिलाएँ। जो गलत हो उसे ठीक करें।",
        "s4_evidence": "आपका सबूत",
        "s4_none": "कोई स्क्रीनशॉट या SMS नहीं जोड़ा गया।",
        "s4_utr": "UTR / ट्रांज़ैक्शन ID (आमतौर पर 12 अंक)",
        "s4_amount": "रकम (₹)",
        "s4_when": "तारीख और समय",
        "s4_bank": "आपका बैंक (वैकल्पिक)",
        "s4_payee": "UPI ID या खाता जिसमें पैसा गया (वैकल्पिक)",
        "s4_need": "1930 कॉल के लिए रकम, UTR और तारीख/समय ज़रूरी हैं।",
        "s4_utr_warn": "UTR आमतौर पर 12 अंकों का होता है। दोबारा जाँचें, या अगर आपका ऐप कोई और ID दिखाता है तो आगे बढ़ें।",
        "s5_head": "आपकी 1930 कॉल स्क्रिप्ट",
        "s5_help": "1930 पर कॉल करें और इसे पढ़ें। हर जानकारी बोलते ही उस पर टिक करें।",
        "s5_script": (
            "नमस्ते, मुझे एक UPI धोखाधड़ी की शिकायत दर्ज करानी है। "
            "{when} को मेरे ₹{amount} गए। "
            "UTR या ट्रांज़ैक्शन नंबर {utr} है। "
            "{route}"
            "कृपया मेरी शिकायत दर्ज करें और पैसे पर रोक लगवाएँ। "
            "कृपया मुझे एक्नॉलेजमेंट नंबर बता दीजिए।"
        ),
        "s5_route": "पैसा मेरे {bank} खाते से {payee} पर गया। ",
        "s5_route_bank": "पैसा मेरे {bank} खाते से गया। ",
        "s5_route_payee": "पैसा {payee} पर गया। ",
        "s5_ticks": "हर जानकारी बोलते ही टिक करें",
        "tick_amount": "रकम",
        "tick_when": "तारीख और समय",
        "tick_utr": "UTR / ट्रांज़ैक्शन ID",
        "tick_bank": "आपका बैंक",
        "tick_payee": "पैसा कहाँ गया",
        "s5_after": "कॉल के बाद",
        "s5_ack": "SMS में आया एक्नॉलेजमेंट नंबर (14 अंक)",
        "s5_ack_ok": "सेव हो गया। यह नंबर संभालकर रखें: आगे हर कदम पर इसकी ज़रूरत होगी।",
        "s5_ack_ncrp": "यह cybercrime.gov.in शिकायत नंबर लगता है (2 से शुरू)। 1930 कॉल का नंबर 3 से शुरू होता है।",
        "s5_ack_bad": "1930 का एक्नॉलेजमेंट नंबर 14 अंकों का होता है और 3 से शुरू होता है। SMS दोबारा देखें।",
        "s5_notes": "अधिकारी ने आपको क्या करने को कहा?",
        "s6_head": "आपके दस्तावेज़",
        "s6_wait": "आपकी शिकायत की जानकारी और बैंक पत्र लिखे और जाँचे जाने के बाद यहाँ दिखेंगे। यह हिस्सा अभी तैयार नहीं है।",
        "s7_head": "आपका केस",
        "s7_wait": "समय-सीमाएँ और रिमाइंडर यहाँ दिखेंगे। यह हिस्सा अभी तैयार नहीं है।",
        "s7_ack": "एक्नॉलेजमेंट नंबर",
        "s7_notes": "अधिकारी ने क्या कहा",
        "s7_none": "अभी नहीं जोड़ा गया",
        "signin_why": "कॉल स्क्रिप्ट तैयार करने और अपना केस रखने के लिए साइन इन करें। 1930 पर कॉल करने के लिए साइन इन ज़रूरी नहीं है।",
        "signin": "Google से साइन इन करें",
        "signed_in": "{name} के रूप में साइन इन",
        "signout": "साइन आउट",
    },
}


HI_MONTHS = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def when_text(lang, d, tm):
    if lang == "hi":
        return f"{d.day} {HI_MONTHS[d.month - 1]} {d.year}, {tm.strftime('%H:%M')} बजे"
    return datetime.combine(d, tm).strftime("%d %b %Y, %I:%M %p")


def inr(amount):
    """Indian digit grouping for reading aloud: 125000 -> 1,25,000. Anything that is not a plain number is left as typed."""
    whole, _, paise = amount.replace(",", "").replace("₹", "").strip().partition(".")
    if not whole.isdigit() or (paise and not paise.isdigit()):
        return amount
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    out = ",".join(groups + [tail])
    return f"{out}.{paise}" if paise.strip("0") else out


def call_script(lang, amount, when, utr, bank="", payee=""):
    """Fixed template, no AI: it can only contain what the victim confirmed."""
    t = T[lang]
    if bank and payee:
        route = t["s5_route"].format(bank=bank, payee=payee)
    elif bank:
        route = t["s5_route_bank"].format(bank=bank)
    elif payee:
        route = t["s5_route_payee"].format(payee=payee)
    else:
        route = ""
    # Digits in groups of 4 are easier to read out over the phone.
    spaced = " ".join(utr[i:i + 4] for i in range(0, len(utr), 4)) if utr.isdigit() else utr
    return t["s5_script"].format(amount=inr(amount), when=when, utr=spaced, route=route)


def check_ack(ack):
    """'ok', 'ncrp' (an NCRP number, starts with 2) or 'bad'. 1930 numbers: 14 digits starting with 3 (MHA SOP 6.2)."""
    if re.fullmatch(r"3\d{13}", ack):
        return "ok"
    if re.fullmatch(r"2\d{13}", ack):
        return "ncrp"
    return "bad"


def ss(key, default):
    return st.session_state.setdefault(key, default)


def nav(ready=True):
    left, right = st.columns(2)
    step = st.session_state.step
    if step > 1 and left.button(t["back"], key=f"back{step}", width="stretch"):
        st.session_state.step -= 1
        st.rerun()
    if step < STEPS and right.button(t["next"], key=f"next{step}", type="primary", width="stretch", disabled=not ready):
        st.session_state.step += 1
        st.rerun()


st.set_page_config(page_title="Golden Hour Assistant", layout="centered")
# Streamlit forgets a widget's value when its screen is not shown; re-saving keeps answers across steps.
KEEP = {"loss_date": date.today(), "loss_time": time(12, 0), "loss_amount": 0, "loss_how": 0, "sms": "",
        "f_amount": "", "f_when": "", "f_utr": "", "f_bank": "", "f_payee": "", "ack": "", "officer_notes": "",
        **{f"tick_{k}": False for k in ("amount", "when", "utr", "bank", "payee")}}
for k, default in KEEP.items():
    st.session_state[k] = st.session_state.get(k, default)
ss("step", 1)
lang = st.radio("Language / भाषा", ["en", "hi"], key="lang", horizontal=True,
                format_func=lambda x: {"en": "English", "hi": "हिन्दी"}[x])
t = T[lang]

# Google sign-in is on only when .streamlit/secrets.toml has an [auth] section; without it the app runs open (local dev, tests).
try:
    auth_on = "auth" in st.secrets
except Exception:  # no secrets file at all
    auth_on = False
signed_in = auth_on and bool(st.user.get("is_logged_in"))
if signed_in:
    who, out = st.columns([3, 1])
    who.caption(t["signed_in"].format(name=st.user.get("name") or st.user.get("email", "")))
    if out.button(t["signout"], key="signout"):
        st.logout()
if auth_on and not signed_in:
    st.session_state.step = 1  # the 1930 call never waits for sign-in; only the later screens do

step = st.session_state.step
st.progress(step / STEPS, text=t["step"].format(n=step))

if step == 1:
    st.title(t["s1_head"])
    st.write(t["s1_why"])
    # tel: opens the phone dialler on a phone; the number is shown too for desktops.
    st.link_button(t["s1_call"], "tel:1930", type="primary", width="stretch")
    st.info(t["s1_blame"])
    if auth_on and not signed_in:
        st.write(t["signin_why"])
        if st.button(t["signin"], key="signin", width="stretch"):
            st.login()
    elif st.button(t["s1_start"], key="start", width="stretch"):
        st.session_state.step = 2
        st.rerun()

elif step == 2:
    st.header(t["s2_head"])
    st.date_input(t["s2_date"], key="loss_date", max_value=date.today())
    st.time_input(t["s2_time"], key="loss_time")
    st.number_input(t["s2_amount"], key="loss_amount", min_value=0, step=100)
    st.radio(t["s2_how"], range(4), key="loss_how", format_func=lambda i: t["s2_how_opts"][i])
    nav(ready=st.session_state.loss_amount > 0)

elif step == 3:
    st.header(t["s3_head"])
    st.write(t["s3_help"])
    shot = st.file_uploader(t["s3_upload"], type=["png", "jpg", "jpeg"], key="shot_upload")
    if shot:
        st.session_state.shot = shot.getvalue()
    st.text_area(t["s3_sms"], key="sms")
    st.caption(t["s3_skip"])
    nav()

elif step == 4:
    st.header(t["s4_head"])
    # Pre-fill from screen 2 the first time this screen opens.
    if not st.session_state.f_amount and st.session_state.loss_amount:
        st.session_state.f_amount = str(st.session_state.loss_amount)
    if not st.session_state.f_when:
        st.session_state.f_when = when_text(lang, st.session_state.loss_date, st.session_state.loss_time)
    st.write(t["s4_help"])
    ev, form = st.columns([1, 1])
    with ev:
        st.subheader(t["s4_evidence"])
        if st.session_state.get("shot"):
            st.image(st.session_state.shot)
        if st.session_state.get("sms"):
            st.code(st.session_state.sms, language=None, wrap_lines=True)
        if not st.session_state.get("shot") and not st.session_state.get("sms"):
            st.caption(t["s4_none"])
    with form:
        # shortcut: the victim types every field; when the Extractor (issue #11) lands it pre-fills these and flags low confidence.
        st.text_input(t["s4_amount"], key="f_amount")
        st.text_input(t["s4_when"], key="f_when")
        st.text_input(t["s4_utr"], key="f_utr")
        st.text_input(t["s4_bank"], key="f_bank")
        st.text_input(t["s4_payee"], key="f_payee")
    utr = st.session_state.f_utr.strip()
    if utr and not re.fullmatch(r"\d{12}", utr):
        st.warning(t["s4_utr_warn"])
    ready = all(st.session_state[k].strip() for k in ("f_amount", "f_when", "f_utr"))
    if not ready:
        st.caption(t["s4_need"])
    nav(ready)

elif step == 5:
    st.header(t["s5_head"])
    st.write(t["s5_help"])
    g = lambda k: st.session_state.get(k, "").strip()
    script = call_script(lang, g("f_amount"), g("f_when"), g("f_utr"), g("f_bank"), g("f_payee"))
    st.markdown(f'<div style="font-size:1.35rem;line-height:1.6;padding:1rem;border-radius:.5rem;'
                f'background:rgba(0,70,60,.08)">{html.escape(script)}</div>', unsafe_allow_html=True)
    st.subheader(t["s5_ticks"])
    for k, field in [("amount", "f_amount"), ("when", "f_when"), ("utr", "f_utr"), ("bank", "f_bank"), ("payee", "f_payee")]:
        if g(field):
            st.checkbox(f"{t['tick_' + k]}: {'₹' + inr(g(field)) if k == 'amount' else g(field)}", key=f"tick_{k}")
    st.subheader(t["s5_after"])
    ack = st.text_input(t["s5_ack"], key="ack").strip().replace(" ", "")
    if ack:
        result = check_ack(ack)
        {"ok": st.success, "ncrp": st.warning, "bad": st.error}[result](t["s5_ack_" + result])
    st.text_area(t["s5_notes"], key="officer_notes")
    nav()

elif step == 6:
    st.header(t["s6_head"])
    # Waits for the Drafter (issue #14) and the Checker (issue #16): never show an unchecked draft.
    st.info(t["s6_wait"])
    nav()

elif step == 7:
    st.header(t["s7_head"])
    ack = st.session_state.get("ack", "").strip()
    st.metric(t["s7_ack"], ack if ack and check_ack(ack.replace(" ", "")) == "ok" else t["s7_none"])
    st.write(f"**{t['s7_notes']}:** {st.session_state.get('officer_notes', '').strip() or t['s7_none']}")
    # Waits for the Case Tracker (issue #18).
    st.info(t["s7_wait"])
    nav()

st.divider()
st.caption(t["never"])
