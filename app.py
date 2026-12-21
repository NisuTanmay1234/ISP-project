"""Golden Hour Assistant: the case flow as a simple Streamlit app (no voice).

Run locally:  streamlit run app.py
Public link:  Streamlit Community Cloud, main file app.py (see README).

This is a thin screen layer over the same code the web app uses: every step calls the functions in
server.py (reader, drafts, checks, case view, case updates) and the step gates in
agents/shared/validation.py, so the two apps cannot drift apart. Demo mode: synthetic cases, no API key,
and "today" is the server's demo date (set GHA_REAL_CLOCK=1 for the real time in India).
The full app with the voice assistant runs with `python3 server.py`.
"""

from __future__ import annotations

from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

import server
from agents import coordinator
from agents.intake import intake
from agents.shared import demo, validation
from agents.tracker import tracker

STEPS = ["What happened", "Add proof", "Check details", "Report it", "Documents", "Your case"]
WHEN = {"just_now": "Just now", "1_2_hours": "1–2 hours ago", "today": "Earlier today", "earlier": "Earlier: pick the date"}
COERCED = {"yes": "Yes", "no": "No", "not_sure": "Not sure"}
FIELD_NAMES = {"amount": "Amount", "datetime": "Date and time", "bank": "Bank", "utr": "UTR", "payee": "Paid to"}
OUTCOMES = {
    "reported_to_bank": "I reported it to my bank",
    "reported_official": "I reported it to 1930 / cybercrime.gov.in",
    "waiting": "No reply from the bank yet",
    "refused": "The bank refused",
    "returned": "The money was returned",
}
TONE = {"urgent": st.error, "act": st.warning, "check": st.warning, "done": st.success}  # tones from server.case_view
TAG = {"say": "SAY", "ask": "ASK", "never": "NEVER"}

st.set_page_config(page_title="Golden Hour Assistant", page_icon="🛡️", layout="centered")
st.markdown(
    """
    <style>
    .stButton button, .stLinkButton a, .stDownloadButton button {min-height: 3rem; font-size: 1.05rem;}
    .hint {color: #555; font-size: 0.95rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

ss = st.session_state
ss.setdefault("step", 0)
for k in ("about", "proof", "details"):
    ss.setdefault(k, {})


def go(step: int) -> None:
    ss.step = step
    ss.moves = ss.get("moves", 0) + 1  # a new screen opens at the top (Streamlit keeps the scroll position)
    st.rerun()


def show_errors(errors: dict) -> None:
    for msg in errors.values():
        st.error(msg)


def call_1930() -> None:
    st.link_button("📞  Call 1930 (cyber crime helpline, free, 24 hours)", "tel:1930", type="primary",
                   use_container_width=True)


def human_dt(iso: str) -> str:
    """'2027-01-06T10:15' as the web app shows it: '6 Jan 2027, 10:15'."""
    dt = validation.parse_txn_datetime(iso) if iso else None
    return f"{dt.day} {dt:%b %Y, %H:%M}" if dt else iso


def summary_text(v: dict) -> str:
    """The downloadable case summary, like the web app's."""
    name, phone, story = (ss.about.get(k, "") for k in ("name", "phone", "story"))
    lines = ["GOLDEN HOUR ASSISTANT · CASE SUMMARY", f"Case ID: {v['case_id']}", f"Status: {v['pill']['text']}",
             f"1930 / NCRP acknowledgement: {v['ack'] or 'not reported yet'}", "", "DETAILS (confirmed by you)"]
    lines += [f"  Name: {name}"] if name else []
    lines += [f"  Phone: {phone}"] if phone else []
    lines += [f"  {k}: {x}" for k, x in v["summary"].items()]
    lines += ["", "WHAT HAPPENED"] + ["  " + x.strip() for x in server.safe_story(story).split("\n")] if story else []
    lines += ["", "WHAT THE OFFICER TOLD YOU TO DO"] + ["  " + x for x in v["officer_notes"].split("\n")] \
        if v.get("officer_notes") else []
    lines += ["", "DEADLINES"] + [f"  {d['title']} ({d['sub']}): {d['right']}" for d in v["deadlines"]]
    lines += [f"  Next check: {v['next_check_label']}", "",
              "OFFICIAL HELP: 1930 (cyber crime helpline) · cybercrime.gov.in · 112 (police emergency)",
              "Golden Hour Assistant helps you prepare. It has not filed a complaint or contacted anyone for you, "
              "and it can't promise that money will be recovered."]
    return "\n".join(lines)


# ---------- on every screen ----------
if ss.get("moves"):
    components.html(f"""<script>/* screen {ss.moves} */
      const d = window.parent.document;
      d.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"], section.main')
        .forEach((e) => e.scrollTo(0, 0));
      window.parent.scrollTo(0, 0);</script>""", height=0)
with st.sidebar:
    st.markdown("### Demo")
    n = server.now()
    st.caption(f"Today in this demo: {n.day} {n:%b %Y, %H:%M} (the sample cases are dated around it).")
    if st.button("Start a new case", key="new_case"):
        for k in list(ss.keys()):
            del ss[k]
        st.rerun()
    st.markdown("---")
    st.caption("Simple version without voice. The full app with the voice assistant runs on your computer "
               "with `python3 server.py`.")
    st.caption("Student demo on synthetic data. Rules come from rules/rulebook.json (checked against the RBI and "
               "MHA documents on 19 Dec 2026). Not legal or financial advice.")

st.info("**Demo** · synthetic cases only · we never ask for your OTP, UPI PIN, CVV, password or any fee.", icon="🧪")
if ss.step > 0:
    st.progress(ss.step / len(STEPS), text=f"Step {ss.step} of {len(STEPS)}: {STEPS[ss.step - 1]}")


# ---------- home ----------
if ss.step == 0:
    st.caption("Help after an online payment scam")
    st.title("Lost money to a scam? Let's work out what to do, together.")
    st.markdown("If money left your account in the last few hours, **call 1930 first**: the helpline can ask "
                "banks to put a hold on money that is still in an account.")
    call_1930()
    st.markdown("Then answer a few questions. In a few minutes you'll have a checked summary, a 1930 call script, "
                "the complaint fields for cybercrime.gov.in, a letter for your bank and your deadlines.")
    if st.button("Start: tell us what happened  →", key="start", use_container_width=True):
        go(1)
    st.markdown("#### Your safety comes first")
    st.markdown("- We never ask for your OTP, UPI PIN, CVV, passwords or any fee.\n"
                "- We never promise your money back, and we never contact anyone on your behalf.\n"
                "- Official reporting happens through **1930**, **cybercrime.gov.in**, your bank and the police. "
                "In danger right now? Call **112**.")
    with st.expander("Open a saved case"):
        cid = st.text_input("Case ID", placeholder="GH-0106-AB2C", key="open_id")
        if st.button("Open case", key="open_case") and cid.strip():
            try:
                ss.case_view = server.case_view(server.get_case(cid.strip()))
                go(6)
            except server.ApiError as e:
                st.error(e.message)

# ---------- 1. What happened ----------
elif ss.step == 1:
    st.header("What happened?")
    st.caption("Short answers are fine. You can fix anything later.")
    a = ss.about
    scam = st.selectbox("What kind of scam was it?", demo.SCAM_TYPES, key="scam_type",
                        index=demo.SCAM_TYPES.index(a["scam_type"]) if a.get("scam_type") in demo.SCAM_TYPES else None,
                        placeholder="Choose one")
    when_keys = list(WHEN)
    when = st.radio("When did the money leave your account?", when_keys, format_func=WHEN.get, key="when",
                    index=when_keys.index(a["when"]) if a.get("when") in WHEN else None)
    when_date = None
    if when == "earlier":
        when_date = st.date_input("Date the money left", key="when_date", max_value=server.now().date(),
                                  value=datetime.fromisoformat(a["when_date"]).date() if a.get("when_date") else None,
                                  format="DD/MM/YYYY")
    coerced_keys = list(COERCED)
    coerced = st.radio("Were you threatened or forced to pay?", coerced_keys, format_func=COERCED.get, key="coerced",
                       index=coerced_keys.index(a["coerced"]) if a.get("coerced") in COERCED else None, horizontal=True)
    pay = st.selectbox("How did the money go? (optional)", intake.PAYMENT_METHODS, key="payment_method",
                       index=intake.PAYMENT_METHODS.index(a["payment_method"]) if a.get("payment_method") in intake.PAYMENT_METHODS
                       else None, placeholder="UPI, net banking, card or wallet")
    story = st.text_area("In a few words, what happened? (optional)", value=a.get("story", ""), key="story",
                         placeholder="I got an SMS that my account would be blocked and clicked the link…")
    st.caption("For your letters (optional):")
    c1, c2 = st.columns(2)
    name = c1.text_input("Your name", value=a.get("name", ""), key="name")
    phone = c2.text_input("Your mobile number", value=a.get("phone", ""), key="phone")
    b1, b2 = st.columns(2)
    if b1.button("← Back", key="back1"):
        go(0)
    if b2.button("Next: add proof  →", type="primary", key="next1"):
        about = {"scam_type": scam, "when": when, "when_date": when_date.isoformat() if when_date else "",
                 "coerced": coerced, "story": story.strip(), "name": name.strip(), "phone": phone.strip(),
                 "payment_method": pay or ""}
        errors = validation.step2(about, server.now().date())
        if errors:
            show_errors(errors)
        else:
            ss.about = about
            go(2)

# ---------- 2. Add proof ----------
elif ss.step == 2:
    st.header("Add proof of the payment")
    st.caption("We read it for you, then you check every detail on the next screen.")

    def read(body: dict, proof: dict) -> None:
        try:
            ss.read = server.api_read(body)
        except server.ApiError as e:
            show_errors(e.errors or {"proof": e.message})
            return
        ss.proof, ss.details = proof, {}  # new proof: the next screen starts from what was read
        go(3)

    tab_sample, tab_sms, tab_img, tab_type = st.tabs(["Sample case", "Paste bank SMS", "Screenshot", "Type it"])
    with tab_sample:
        samples = demo.all_samples()
        pick = st.radio("Try the demo with a made-up case", list(samples), key="sample")
        st.code(samples[pick]["sms"], language=None, wrap_lines=True)
        st.caption("Using a sample also sets the kind of scam and whether you were forced to pay.")
        if st.button("Use this sample", type="primary", key="use_sample"):
            ss.about.update(scam_type=samples[pick]["scam_type"], coerced="yes" if samples[pick]["coerced"] else "no")
            ss.image = None
            read({"kind": "sample", "sample_id": pick}, {"kind": "sample"})
    with tab_sms:
        sms = st.text_area("Paste the debit SMS from your bank", height=120, key="sms")
        if st.button("Read this SMS", type="primary", key="read_sms", disabled=not sms.strip()):
            ss.image = None
            read({"kind": "sms", "text": sms}, {"kind": "sms", "text": sms})
    with tab_img:
        img = st.file_uploader("Payment screenshot", type=["png", "jpg", "jpeg"], key="img")
        st.caption("This simple version doesn't read screenshots. You'll type the details beside it on the next "
                   "screen. (The full app reads them in your browser.)")
        if img and st.button("Use this screenshot", type="primary", key="use_img"):
            ss.image = img.getvalue()
            read({"kind": "image", "has_image": True}, {"kind": "image", "has_image": True})
    with tab_type:
        st.markdown("No SMS or screenshot? Type the details yourself on the next screen.")
        if st.button("Type the details", key="manual"):
            ss.image = None
            read({"kind": "manual"}, {"kind": "manual"})
    if st.button("← Back", key="back2"):
        go(1)

# ---------- 3. Check details ----------
elif ss.step == 3:
    st.header("Is this right?")
    r = ss.read
    f = r["fields"]
    if r.get("evidence_text"):
        st.markdown("**From your SMS** (account numbers hidden):")
        st.code(r["evidence_text"], language=None, wrap_lines=True)
    elif ss.get("image"):
        st.image(ss.image, caption="Your screenshot", width=300)
    if r.get("note"):
        st.info(r["note"])
    for s in r.get("scam_signs", []):
        st.warning(f"⚠️ Scam sign: this message {s['label']}. Don't follow it. We only read it.\n\n> {s['quote']}")

    def flag(key: str) -> None:
        v = f[key]
        if v["status"] == "missing":
            st.caption("⚠️ " + v.get("note", "We couldn't find this. Please type it."))
        elif v["status"] == "check":
            st.caption("⚠️ Please check this one carefully.")

    d = ss.details
    amount = st.text_input("Amount lost (₹)", value=d.get("amount", f["amount"]["value"]), key="amount")
    flag("amount")
    dt_text = d.get("datetime") or f["datetime"]["value"]
    dt0 = validation.parse_txn_datetime(dt_text) if dt_text else None
    c1, c2 = st.columns(2)
    day = c1.date_input("Date of payment", value=dt0.date() if dt0 else None, format="DD/MM/YYYY", key="txn_date",
                        max_value=server.now().date())
    tm = c2.time_input("Time of payment", value=dt0.time() if dt0 and f["datetime"]["status"] != "missing" else None,
                       step=60, key="txn_time")
    flag("datetime")
    bank0 = d.get("bank", f["bank"]["value"])
    bank = st.selectbox("Your bank", demo.BANKS, index=demo.BANKS.index(bank0) if bank0 in demo.BANKS else None,
                        placeholder="Choose your bank", key="bank")
    flag("bank")
    utr_missing = st.checkbox("I don't have the UTR yet", value=d.get("utr_missing", False), key="utr_missing")
    utr = "" if utr_missing else st.text_input("UTR / transaction ID (12 digits)", value=d.get("utr", f["utr"]["value"]),
                                               key="utr")
    if not utr_missing:
        flag("utr")
    payee_unknown = st.checkbox("I don't know where the money went", value=d.get("payee_unknown", False),
                                key="payee_unknown")
    payee = "" if payee_unknown else st.text_input("Where the money went (UPI ID or account)",
                                                   value=d.get("payee", f["payee"]["value"]), key="payee")
    if not payee_unknown:
        flag("payee")
    last4 = st.text_input("Last 4 digits of your account (optional, for the bank letter)",
                          value=d.get("account_last4", ""), max_chars=4, key="last4")
    flagged = [FIELD_NAMES[k] for k, v in f.items() if v["status"] != "clear"]
    checked = st.checkbox("I have checked every detail above against my proof" +
                          (f" (especially: {', '.join(flagged)})" if flagged else ""), key="checked_all")

    b1, b2 = st.columns(2)
    if b1.button("← Back", key="back3"):
        go(2)
    if b2.button("Yes, this is right  →", type="primary", key="confirm"):
        details = {"amount": amount, "datetime": f"{day:%Y-%m-%d}T{tm:%H:%M}" if day and tm else "",
                   "bank": bank or "", "utr": utr, "utr_missing": utr_missing, "payee": payee,
                   "payee_unknown": payee_unknown, "account_last4": last4,
                   "unresolved": [] if checked else (flagged or ["all"])}
        try:
            built = server.api_drafts({"about": ss.about, "proof": ss.proof, "details": details})
        except server.ApiError as e:
            show_errors(e.errors or {"x": e.message})
        else:
            ss.details, ss.built, ss.ack = details, built, ss.get("ack", "")
            ss.advice = coordinator.advice({**ss.about, "datetime": details["datetime"]}, "en", server.now())
            go(4)

# ---------- 4. Report it ----------
elif ss.step == 4:
    b = ss.built
    tri = b["triage"]
    hrs = tri["hours_since_loss"]
    ago = ("less than an hour" if hrs < 1 else f"{round(hrs)} hour{'s' if round(hrs) != 1 else ''}" if hrs < 48
           else f"{round(hrs / 24)} days")
    if ss.about.get("coerced") == "yes":
        st.error("**You were forced to pay, so this is urgent.** Report it as soon as you can. In danger? Call 112.")
    elif tri["urgency"] == "high":
        st.error(f"**Your payment was {ago} ago.** Reporting it now gives the best chance to have the money put on "
                 "hold while it is still in an account.")
    else:
        st.warning(f"Your payment was {ago} ago. Reporting it still helps: money can be on hold further along the chain.")
    st.header("Report it")
    st.markdown("**Two official ways to report**")
    call_1930()
    st.link_button("File online at cybercrime.gov.in → Report Cyber Crime → Financial Fraud",
                   "https://cybercrime.gov.in", use_container_width=True)

    st.subheader("If you call 1930, say this")
    st.caption(("✓ Checked against the details you confirmed" if b["passed"] else "⚠️ The check found a problem") +
               f" · scam type: {tri['scam_type']}")
    for line in b["call_script"]["en"]:
        st.markdown(f"**{TAG[line['tag']]}** · {line['text']}")
    with st.expander("हिंदी में (Hindi)"):
        for line in b["call_script"]["hi"]:
            st.markdown(f"**{TAG[line['tag']]}** · {line['text']}")

    g = ss.advice["guidance"]
    with st.container(border=True):
        st.markdown(f"**{g['headline']}**")
        st.markdown("\n".join(f"- {s}" for s in g["steps"]))
        st.caption(g["note"])

    d = ss.details
    with st.container(border=True):  # call companion (#50): a helper only, not a gate
        st.markdown("**On the call**")
        st.caption("Tick each detail once you have said it, so you don't lose your place. Nothing here is required.")
        said = {"Amount": f"₹{int(str(d['amount']).replace(',', '')):,}" if str(d.get("amount", "")).replace(",", "").isdigit()
                else d.get("amount", ""),
                "Date & time": human_dt(d.get("datetime", "")),
                "UTR number": demo.spaced_utr(d["utr"]) if d.get("utr") else "—",
                "Bank": d.get("bank", ""),
                "Where the money went": demo.mask(d.get("payee") or "", account=True) or "—"}
        for i, (label, value) in enumerate(said.items()):
            st.checkbox(f"**{label}** · {value}", key=f"said_{i}")

    ack = st.text_input("Acknowledgement number (optional)", value=ss.get("ack", ""), key="ack_in",
                        placeholder="e.g. 3120 1260 0123 45")
    if ack.strip():
        ok, msg = tracker.check_ack_number(ack)
        (st.success if ok else st.error)(("✓ " if ok else "") + msg)
    st.caption("Already reported? Add the 14-digit number from the SMS (it starts with 3 for a 1930 call, or 2 for "
               "cybercrime.gov.in). Not yet? Leave it empty and continue; you can still report later.")
    officer = st.text_area("What did the officer tell you to do? (optional)", value=ss.get("officer", ""),
                           max_chars=validation.OFFICER_NOTES_MAX, key="officer_in",
                           placeholder="e.g. Visit the cyber cell with your bank statement")
    st.caption("Saved with your case. Long numbers are hidden except the last 4 digits. The call is not recorded.")
    b1, b2 = st.columns(2)
    if b1.button("← Back", key="back4"):
        go(3)
    if b2.button("Next: documents  →", type="primary", key="next4"):
        errors = validation.step5(ack, officer)
        if errors:
            show_errors(errors)
        else:
            ss.ack = "".join(ack.split())
            ss.officer = officer  # the server masks it when the case is saved (server.officer_notes)
            body = {"about": ss.about, "proof": ss.proof, "details": ss.details, "ack": ss.ack}
            ss.built = server.api_drafts(body)  # the letters now carry the acknowledgement number
            go(5)

# ---------- 5. Documents ----------
elif ss.step == 5:
    b = ss.built
    st.header("Your documents")
    if not b["passed"]:
        st.error("Your NCRP fields and bank letter didn't pass our final check, so we are not showing them. "
                 "Calling 1930 matters most. You can still do that now.")
        call_1930()
        if st.button("← Back to the call script", key="back5"):
            go(4)
        st.stop()
    st.success("  ·  ".join(("✓ " if c["ok"] else "✗ ") + c["label"] for c in b["checks"]))

    st.subheader("1. NCRP complaint (cybercrime.gov.in)")
    st.caption("Go to cybercrime.gov.in → Report Cyber Crime → Financial Fraud, and copy each field into the form.")
    for k, v in b["ncrp_fields"].items():
        if v:
            st.markdown(f"**{k}**")
            st.code(v, language=None, wrap_lines=True)

    bank_s = demo.BANK_SHORT.get(ss.details["bank"], ss.details["bank"])
    st.subheader(f"2. {bank_s} dispute letter")
    st.caption("Send it from your registered email or take it to your branch, and ask for a reference number.")
    st.code(b["bank_letter"], language=None, wrap_lines=True)
    st.download_button("Download the bank letter", b["bank_letter"], file_name="bank-dispute-letter.txt", key="dl_letter")

    with st.expander("What to keep ready"):
        st.markdown("\n".join(f"- {x}" for x in ss.advice["documents"]))
    st.caption("🔒 The restoration claim and escalation letter unlock on the next step, once your case is saved.")

    reviewed = st.checkbox("I have read both and they are correct.", key="reviewed")
    st.markdown('<p class="hint">Nothing is sent without your approval. This app never files, calls or contacts '
                'anyone for you.</p>', unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    if b1.button("← Back", key="back5"):
        go(4)
    if b2.button("Save and open my case  →", type="primary", key="save_case"):
        body = {"start": {"details_confirmed": True}, "about": ss.about, "proof": ss.proof, "details": ss.details,
                "ack": ss.get("ack", ""), "officer_notes": ss.get("officer", ""), "attachments": [],
                "reviewed": {"ncrp_viewed": True, "letter_viewed": True, "confirmed": reviewed}}
        try:
            ss.case_view = server.api_create_case(body)
        except server.ApiError as e:
            show_errors(e.errors or {"x": e.message})
        else:
            go(6)

# ---------- 6. Your case ----------
elif ss.step == 6:
    v = ss.case_view
    st.header("Your case")
    TONE[v["pill"]["tone"]](v["pill"]["text"])
    st.markdown(f"Case ID **`{v['case_id']}`** · note it down to come back later.")
    st.caption("On the public Streamlit link, saved cases are kept on temporary disk and can disappear when the app "
               "restarts. Download your summary to keep it.")
    if v["ack"]:
        st.markdown(f"Acknowledgement number from 1930 / NCRP: **{v['ack']}**")
    else:
        st.warning("Not reported yet. Call 1930 or file at cybercrime.gov.in, then add the acknowledgement number "
                   "with “Update your case” below.")
        call_1930()
    if v["regime_note"]:
        st.warning(v["regime_note"])
    if v.get("officer_notes"):
        with st.container(border=True):
            st.markdown("**What the officer told you to do**")
            st.text(v["officer_notes"])  # masked by the server before it was saved

    st.subheader("Deadlines")
    for d in v["deadlines"]:
        TONE.get(d["tone"], st.info)(f"**{d['title']}** · {d['sub']} — **{d['right']}**")
    st.caption(v["rules_line"])
    st.markdown(f"Next check: **{v['next_check_label']}**. No reply from {v['bank_short']} by "
                f"**{v['escalation_from_label']}**? The escalation letter below is for you to approve and send.")

    st.subheader("Letters")
    res, esc = v["letters"]["restoration"], v["letters"]["escalation"]
    with st.expander(f"Restoration claim · ready · asks police to restore any money put on hold ({v['summary']['Amount']})"):
        st.code(res["text"], language=None, wrap_lines=True)
        st.caption(res["rule"])
        st.download_button("Approve and download", res["text"], file_name="restoration-claim.txt", key="dl_res")
    with st.expander("Escalation letter · " + ("ready" if esc["ready"] else f"from {v['escalation_from_label']}")):
        st.code(esc["text"], language=None, wrap_lines=True)
        st.caption(esc["rule"])
        if esc["ready"]:
            st.download_button("Approve and download", esc["text"], file_name="escalation-letter.txt", key="dl_esc")
        else:
            st.caption(f"Ready on {v['escalation_from_label']} if {v['bank_short']} has not replied.")
    st.caption("You send every letter yourself.")

    st.subheader("Case summary")
    st.table([{"Detail": k, "Value": x} for k, x in v["summary"].items()])
    st.download_button("Download summary", summary_text(v), file_name=f"golden-hour-case-{v['case_id']}.txt",
                       key="dl_summary")
    with st.expander("NCRP fields and bank letter"):
        st.code("\n".join(f"{k}: {x}" for k, x in v["drafts"]["ncrp_fields"].items() if x), language=None,
                wrap_lines=True)
        st.code(v["drafts"]["bank_letter"], language=None, wrap_lines=True)

    st.subheader("Getting money back")
    st.markdown(f"- {v['restoration_note']}\n"
                "- Only money that was put on hold can be restored. A 1930 call does not reverse the payment, and "
                "nobody can promise the money comes back.")

    st.subheader("Update your case")
    with st.form("update"):
        outcome = st.radio("What happened?", list(OUTCOMES), format_func=OUTCOMES.get, index=None, key="outcome")
        c1, c2 = st.columns(2)
        on = c1.date_input("Date you reported to the bank", value=None, format="DD/MM/YYYY", key="bank_on",
                           max_value=server.now().date())
        ref = c2.text_input("Bank reference (optional)", key="bank_ref")
        new_ack = st.text_input("Acknowledgement number (if you reported to 1930 / cybercrime.gov.in)", key="new_ack")
        new_notes = st.text_area("What did the officer tell you to do? (optional)", key="new_notes",
                                 max_chars=validation.OFFICER_NOTES_MAX)
        if st.form_submit_button("Save update", key="save_update"):
            body = {"outcome": outcome, "bank_reference": ref, "ack": new_ack, "officer_notes": new_notes,
                    "bank_reported_on": on.isoformat() if on else ""}
            try:
                ss.case_view = server.api_update_case(v["case_id"], body)
                st.rerun()
            except server.ApiError as e:
                show_errors(e.errors or {"x": e.message})

    with st.expander("Case history"):
        st.markdown("\n".join(f"- {h}" for h in v["history"]))
