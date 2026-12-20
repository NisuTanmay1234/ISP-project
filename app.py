"""Golden Hour Assistant: the case flow, screen by screen.

Demo mode: runs with no API key, on synthetic cases. The AI agents (Extractor,
Triage, Drafter, Checker) are stood in for by code in agents/shared/demo.py until they
are built.
"""

from datetime import date, datetime, timedelta, timezone

import streamlit as st

from agents.shared import demo
from agents.drafting import prechecks
from agents.tracker import tracker
from agents.shared.models import CaseFile, ExtractedField, ExtractedRecord

IST = timezone(timedelta(hours=5, minutes=30), "IST")  # India has no daylight saving
STEPS = ["Act now", "What happened", "Add proof", "Is this right?", "Call 1930", "Your documents", "Your case"]
DEMO_NOW = datetime(2027, 1, 5, 15, 10)

st.set_page_config(page_title="Golden Hour Assistant", page_icon="🛡️", layout="centered")
st.markdown(
    """
    <style>
    .big-call {font-size: 1.35rem; line-height: 1.6;}
    .stButton button, .stLinkButton a {min-height: 3rem; font-size: 1.1rem;}
    .hint {color: #555; font-size: 0.95rem;}
    .warn {background: #fff4e5; border-left: 4px solid #f59e0b; padding: .3rem .6rem; margin: .2rem 0;}
    </style>
    """,
    unsafe_allow_html=True,
)

ss = st.session_state
ss.setdefault("step", 0)
ss.setdefault("history", [])


def now() -> datetime:
    return DEMO_NOW if ss.get("demo_clock", True) else datetime.now(IST).replace(tzinfo=None)


def go(step: int) -> None:
    ss.step = step
    st.rerun()


def log(event: str) -> None:
    ss.history.append(f"{now():%d %b %Y %H:%M} · {event}")


def txn_date(case: CaseFile) -> date:
    return datetime.strptime(case.record.txn_datetime.value, "%Y-%m-%d %H:%M").date()


# ---------- sidebar ----------
with st.sidebar:
    st.markdown("### Demo settings")
    ss.demo_clock = st.toggle("Use demo clock (5 Jan 2027, 3:10 pm)", value=ss.get("demo_clock", True),
                              help="The sample cases are dated around this time. Turn off to use the real time in India.")
    st.caption(f"App time: {now():%d %b %Y, %I:%M %p}")
    if st.button("Start a new case"):
        for k in list(ss.keys()):
            del ss[k]
        st.rerun()
    st.markdown("---")
    st.caption("Student demo on synthetic data. Rules in rules/rulebook.json are not yet verified "
               "against the source documents. This app never files, calls, freezes money or contacts a bank.")

st.info("**Demo** · synthetic cases only · never enter a real OTP, PIN, password or bank details.", icon="🧪")
if ss.step > 0:
    st.progress((ss.step + 1) / len(STEPS), text=f"Step {ss.step + 1} of {len(STEPS)}: {STEPS[ss.step]}")


# ---------- 1. Act now ----------
if ss.step == 0:
    st.title("Lost money to a UPI scam?")
    st.markdown("## Call **1930** now")
    st.markdown("The national cyber-fraud helpline can ask banks to **put a hold on the money** "
                "while it is still in an account. The sooner you call, the better the chance. "
                "Call even if some hours have passed.")
    st.link_button("📞  Call 1930 now", "tel:1930", type="primary", use_container_width=True)
    st.markdown("*This happens to careful people. Speed matters more than blame.*")
    st.markdown("Not ready to call yet? In about 3 minutes we'll prepare exactly what to say.")
    if st.button("Help me prepare the call  →", use_container_width=True):
        log("Started a case")
        go(1)
    st.markdown('<p class="hint">We will never ask for your OTP, PIN, password or any fee.</p>',
                unsafe_allow_html=True)
    with st.expander("Continue a saved case"):
        cid = st.text_input("Case ID", placeholder="GH-20270105-151000")
        if st.button("Open case") and cid:
            case = tracker.load_case(cid.strip())
            if case is None:
                st.error("No saved case with that ID on this server.")
            else:
                ss.case = case
                ss.history = case.history
                go(6)

# ---------- 2. What happened ----------
elif ss.step == 1:
    st.header("What happened?")
    st.caption("Short answers are fine. You can fix anything later.")
    ss.scam_type = st.selectbox("How were you cheated?", demo.SCAM_TYPES,
                                index=demo.SCAM_TYPES.index(ss.get("scam_type", demo.SCAM_TYPES[0])))
    ss.coerced = st.checkbox("Someone pressured or threatened me into paying", value=ss.get("coerced", False))
    ss.story = st.text_area("In a few words, what happened? (optional)", value=ss.get("story", ""),
                            placeholder="I got an SMS that my account would be blocked and clicked the link…")
    c1, c2 = st.columns(2)
    ss.name = c1.text_input("Your name (for the drafts)", value=ss.get("name", ""))
    ss.phone = c2.text_input("Your phone number (for the drafts)", value=ss.get("phone", ""))
    b1, b2 = st.columns(2)
    if b1.button("← Back"):
        go(0)
    if b2.button("Next  →", type="primary"):
        go(2)

# ---------- 3. Add proof ----------
elif ss.step == 2:
    st.header("Add proof of the payment")
    st.caption("We read it for you, then you check every detail.")
    tab_sample, tab_sms, tab_img, tab_type = st.tabs(["Sample case", "Paste bank SMS", "Screenshot", "Type it"])

    with tab_sample:
        st.markdown("Try the demo with a made-up case.")
        name = st.radio("Sample", list(demo.SAMPLE_CASES), label_visibility="collapsed")
        st.code(demo.SAMPLE_CASES[name]["sms"], language=None, wrap_lines=True)
        if st.button("Use this sample", type="primary"):
            s = demo.SAMPLE_CASES[name]
            ss.evidence = {"kind": "sms", "text": s["sms"]}
            ss.record = demo.read_sms(s["sms"], s["bank"])
            ss.scam_type, ss.coerced = s["scam_type"], s["coerced"]
            ss.name = ss.get("name") or "Sunita Sharma"
            ss.phone = ss.get("phone") or "98XXXXXX10"
            log(f"Used sample case: {name}")
            go(3)

    with tab_sms:
        sms = st.text_area("Paste the debit SMS from your bank", height=120)
        if st.button("Read this SMS", type="primary", disabled=not sms.strip()):
            ss.evidence = {"kind": "sms", "text": sms}
            ss.record = demo.read_sms(sms)
            log("Pasted a bank SMS")
            go(3)

    with tab_img:
        img = st.file_uploader("Payment screenshot", type=["png", "jpg", "jpeg"])
        st.caption("Reading screenshots needs the AI Extractor, which is still being built. "
                   "You will type the details beside your screenshot on the next screen.")
        if img and st.button("Use this screenshot", type="primary"):
            ss.evidence = {"kind": "image", "bytes": img.getvalue()}
            ss.record = ExtractedRecord(missing_fields=["utr", "amount_inr", "txn_datetime", "bank", "payee_handle"])
            log("Uploaded a screenshot")
            go(3)

    with tab_type:
        st.markdown("No SMS or screenshot? Type the details yourself on the next screen.")
        if st.button("Type the details"):
            ss.evidence = {"kind": "none"}
            ss.record = ExtractedRecord(missing_fields=["utr", "amount_inr", "txn_datetime", "bank", "payee_handle"])
            go(3)

    if st.button("← Back"):
        go(1)

# ---------- 4. Is this right? ----------
elif ss.step == 3:
    st.header("Is this right?")
    rec: ExtractedRecord = ss.record
    ev = ss.get("evidence", {"kind": "none"})
    if ev["kind"] == "sms":
        st.markdown("**From your SMS:**")
        st.code(demo.mask(ev["text"]), language=None, wrap_lines=True)
    elif ev["kind"] == "image":
        st.image(ev["bytes"], caption="Your screenshot", width=300)

    def val(key: str) -> str:
        f = getattr(rec, key)
        return f.value if f else ""

    def flag(key: str) -> None:
        f = getattr(rec, key)
        if f is None:
            st.markdown('<div class="warn">We could not find this. Please type it.</div>', unsafe_allow_html=True)
        elif f.confidence < 0.8:
            st.markdown('<div class="warn">Please check this one carefully.</div>', unsafe_allow_html=True)

    amount = st.text_input("Amount lost (₹)", value=ss.get("c_amount", val("amount_inr")))
    flag("amount_inr")
    utr = st.text_input("UTR / transaction ID (12 digits)", value=ss.get("c_utr", val("utr")))
    flag("utr")
    parsed = demo.parse_sms_datetime(val("txn_datetime"))
    default_dt = ss.get("c_dt") or parsed or (now() - timedelta(minutes=30))
    c1, c2 = st.columns(2)
    d = c1.date_input("Date of payment", value=default_dt.date(), format="DD/MM/YYYY")
    t = c2.time_input("Time of payment", value=default_dt.time().replace(second=0, microsecond=0))
    flag("txn_datetime")
    bank_default = ss.get("c_bank", val("bank"))
    bank = st.selectbox("Your bank", demo.BANKS,
                        index=demo.BANKS.index(bank_default) if bank_default in demo.BANKS else len(demo.BANKS) - 1)
    flag("bank")
    payee = st.text_input("Where the money went (UPI ID or account)", value=ss.get("c_payee", val("payee_handle")))
    flag("payee_handle")

    b1, b2 = st.columns(2)
    if b1.button("← Back"):
        go(2)
    if b2.button("Yes, this is right  →", type="primary"):
        txn_dt = datetime.combine(d, t)
        problems = [p for p in (prechecks.check_amount(amount), prechecks.check_utr(utr),
                                prechecks.check_datetime(txn_dt, now())) if p]
        if problems:
            for p in problems:
                st.error(p)
        else:
            ss.c_amount, ss.c_utr, ss.c_dt, ss.c_bank, ss.c_payee = amount, utr.strip(), txn_dt, bank, payee.strip()
            amt = prechecks.parse_amount(amount)
            src = "sms" if ev["kind"] == "sms" else "typed"  # screenshots are not read yet: the victim types
            confirmed = {"amount_inr": str(amt), "utr": ss.c_utr, "txn_datetime": f"{txn_dt:%Y-%m-%d %H:%M}",
                         "bank": bank, "payee_handle": demo.mask(ss.c_payee, account=True)}
            ss.record = ExtractedRecord(**{k: ExtractedField(value=v, confidence=1.0, source=src)
                                           for k, v in confirmed.items() if v},
                                        missing_fields=[k for k, v in confirmed.items() if not v])
            ss.triage = demo.triage(ss.get("scam_type", "Other"), ss.get("coerced", False), txn_dt, now())
            ss.drafts = demo.draft(ss.get("name", ""), ss.get("phone", ""), amt, ss.c_utr, txn_dt, bank,
                                   ss.c_payee, ss.triage, ss.get("story", ""))
            log("Confirmed the payment details")
            go(4)

# ---------- 5. Call 1930 ----------
elif ss.step == 4:
    tri = ss.triage
    if tri.urgency == "high":
        st.error(f"⏱️ Your payment was {tri.hours_since_loss:g} hours ago. Call 1930 **now**: "
                 "a hold works only while the money is still in an account.")
    else:
        st.warning(f"Your payment was {tri.hours_since_loss:g} hours ago. Call 1930 anyway: "
                   "money can still be on hold further along the chain.")
    st.header("Your 1930 call script")
    st.link_button("📞  Call 1930", "tel:1930", type="primary", use_container_width=True)
    st.caption("Keep this screen open during the call. Tick each detail once you've said it.")
    for i, line in enumerate(ss.drafts.call_script.splitlines()):
        st.checkbox(line, key=f"said_{i}")
    st.markdown("---")
    st.subheader("After the call")
    st.markdown("You'll get an SMS with a **14-digit acknowledgement number** (it starts with 3).")
    ack = st.text_input("Acknowledgement number", value=ss.get("ack", "") or "")
    if ack:
        ok, msg = tracker.check_ack_number(ack)
        (st.success if ok else st.error)(("✓ Looks right: " if ok else "") + msg)
    officer = st.text_area("What did the officer tell you to do?", value=ss.get("officer", ""), max_chars=1000)
    st.caption("We do not record the call.")
    b1, b2 = st.columns(2)
    if b1.button("← Back"):
        go(3)
    if b2.button("Next: my documents  →", type="primary"):
        ok, _ = tracker.check_ack_number(ack) if ack else (True, "")
        if not ok:
            st.error("Fix the acknowledgement number, or leave it empty for now.")
        else:
            ss.ack = "".join(ack.split()) or None
            ss.officer = demo.mask(officer.strip())  # long digit runs hidden, as in the web app
            if ss.ack:
                log(f"Called 1930, acknowledgement {ss.ack}")
            if ss.officer:
                log(f"Officer said: {ss.officer}")
            go(5)

# ---------- 6. Your documents ----------
elif ss.step == 5:
    st.header("Your documents")
    amt = prechecks.parse_amount(ss.c_amount)
    drafts = ss.drafts
    problems = prechecks.check_draft_text(drafts.bank_letter, amt, ss.c_utr) + \
        prechecks.check_draft_text("\n".join(drafts.ncrp_fields.values()), amt, ss.c_utr) + \
        prechecks.check_draft_text(drafts.call_script, amt, ss.c_utr)
    if problems:
        st.error("We could not finish your documents safely. Please call 1930 and tell them the details you confirmed.")
        for p in problems:
            st.markdown(f"- {p}")
    else:
        st.success("✓ Checked: amount, UTR and safety rules")
        st.subheader("1. Complaint on cybercrime.gov.in")
        st.markdown("Go to **cybercrime.gov.in** → *Report Cyber Crime* → *Financial Fraud*. "
                    "Copy each field below into the form. Use your acknowledgement number if you called 1930.")
        for k, v in drafts.ncrp_fields.items():
            st.markdown(f"**{k}**")
            st.code(v, language=None, wrap_lines=True)
        st.subheader("2. Letter to your bank")
        st.markdown("Send it from your registered email or take it to your branch, and ask for a reference number.")
        letter = drafts.bank_letter
        if ss.get("ack"):
            letter = letter.replace("[add the 14-digit number from the SMS]", ss.ack)
        st.code(letter, language=None, wrap_lines=True)
    b1, b2 = st.columns(2)
    if b1.button("← Back"):
        go(4)
    if b2.button("Next: track my case  →", type="primary"):
        if "case" not in ss:
            ss.case = CaseFile(
                case_id=tracker.new_case_id(now()),
                record=ss.record,
                triage=ss.triage,
                drafts=ss.drafts,
                ack_number=ss.get("ack"),
                reported_at=now() if ss.get("ack") else None,
                deadlines=tracker.compute_deadlines(ss.c_dt.date()),
                status="reported" if ss.get("ack") else "draft",
                history=ss.history,
                officer_notes=ss.get("officer") or None,
            )
        go(6)

# ---------- 7. Your case ----------
elif ss.step == 6:
    case: CaseFile = ss.case
    st.header("Your case")
    st.markdown(f"Case ID: `{case.case_id}` · Status: **{case.status}**")
    today = now().date()

    regime_txt = "from 1 Jan 2027 (RBI directions)" if case.triage.regime == "from_2027" else "before 2027 (RBI 2017 circular)"
    st.caption(f"Your payment falls under the rules {regime_txt}. Dates come from rules/rulebook.json (not yet verified).")
    labels = {
        "report_to_bank_and_ncrp": "Report to your bank and on cybercrime.gov.in",
        "report_to_bank": "Report to your bank (3 working days)",
        "bank_resolution": "Bank should resolve your complaint",
    }
    for key, due in case.deadlines.items():
        left = tracker.days_left(due, today)
        msg = f"**{labels.get(key, key)}** by **{due:%d %b %Y}**"
        if left < 0:
            st.error(f"{msg} · passed {-left} day(s) ago. Report anyway.")
        elif left <= 1:
            st.warning(f"{msg} · {'today' if left == 0 else 'tomorrow'}")
        else:
            st.info(f"{msg} · {left} days left")

    st.subheader("Update your case")
    with st.form("update"):
        ack = st.text_input("1930 acknowledgement number", value=case.ack_number or "")
        bank_on = st.date_input("Date you reported to your bank (if done)", value=None, format="DD/MM/YYYY")
        note = st.text_input("Anything else that happened")
        if st.form_submit_button("Save update"):
            if ack:
                ok, msg = tracker.check_ack_number(ack)
                if not ok:
                    st.error(msg)
                    st.stop()
                case.ack_number = "".join(ack.split())
                case.reported_at = case.reported_at or now()
                case.status = "reported"
            if bank_on:
                case.deadlines = tracker.compute_deadlines(txn_date(case), bank_on)
                case.history.append(f"{now():%d %b %Y %H:%M} · Reported to bank on {bank_on:%d %b %Y}")
            if note.strip():
                case.history.append(f"{now():%d %b %Y %H:%M} · {note.strip()}")
            st.rerun()

    st.subheader("Getting money back later")
    amount = int(case.record.amount_inr.value) if case.record.amount_inr else 0
    if amount:
        st.markdown(f"- {tracker.restoration_note(amount)}")
    st.markdown("- Only money that was put on hold can be restored. A 1930 call does not reverse the payment "
                "or register an FIR, and nobody can promise the money comes back.\n"
                "- When police tell you money is on hold, apply for restoration. "
                "Escalation and restoration letters are coming in a later version (issue #21).")

    if st.button("💾 Save my case", type="primary"):
        tracker.save_case(case)
        st.success(f"Saved. Use case ID `{case.case_id}` on the first screen to come back.")
        st.caption("On the public demo link, saved cases can be wiped when the app restarts.")

    with st.expander("Case history"):
        for h in case.history:
            st.markdown(f"- {h}")
    if st.button("← Back to documents"):
        go(5)
