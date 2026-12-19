import json, os, uuid
from datetime import datetime, timezone
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from agents.extractor import extract_evidence
from agents.triage import triage_case
from agents.drafter import draft_documents
from agents.checker import check_drafts
from agents.tracker import calculate_deadlines

load_dotenv()
st.set_page_config(page_title="Golden Hour Assistant", page_icon="🌅", layout="wide")
st.markdown("""
<style>
.stApp {background:#fffaf2}
.hero {padding:2rem 2.2rem;border-radius:20px;background:linear-gradient(120deg,#fff0d8,#ffe0b8);margin-bottom:1rem}
.hero h1 {color:#522d1c;font-size:2.5rem;margin:0}
.hero p {color:#613d2c;font-size:1.08rem}
div.stButton>button[kind="primary"] {background:#a73525;color:white;border:0}
</style>
""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🌅 Golden Hour Assistant</h1><p>You are not alone. Let’s organise the next steps, one at a time.</p></div>', unsafe_allow_html=True)
st.error("If money has just been taken, call India’s cyber-fraud helpline 1930 promptly. You can also use the official National Cyber Crime Reporting Portal: https://cybercrime.gov.in/")
st.warning("Demo safety: use synthetic data only. This assistant prepares drafts; it does not file complaints, call authorities, contact banks or freeze funds. Never enter an OTP, PIN, password or CVV.")
provider = os.getenv("AI_PROVIDER", "mock").lower()
if provider == "anthropic":
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.error("AI_PROVIDER is set to anthropic but ANTHROPIC_API_KEY is missing. Set AI_PROVIDER=mock to use the simulated demo.")
    else:
        st.info("Claude mode enabled. Outputs are AI-generated and still require human review.")
else:
    st.info("🧪 SIMULATED DEMO MODE — no AI model or API key is used. Pasted synthetic SMS is parsed with simple patterns; screenshot OCR is unavailable. Documents are templates, not legal advice.")
st.header("1. Share transaction evidence")
left, right = st.columns(2)
with left:
    sms = st.text_area("Paste the bank SMS or transaction text", height=180, placeholder="Example (synthetic): INR 2,500 debited ... UTR ...")
with right:
    upload = st.file_uploader("Or upload a payment screenshot", type=["png","jpg","jpeg","webp"])
st.caption("Only use synthetic/sample evidence. In simulated demo mode, paste a synthetic SMS; screenshot OCR is not available.")
with st.form("intake"):
    st.subheader("2. Tell us what happened")
    scam_type = st.selectbox("What kind of incident was it?", ["UPI/payment fraud","Phishing link or fake website","Remote-access / screen-sharing scam","Impersonation / digital arrest threat","Investment or job scam","Other / not sure"])
    coerced = st.radio("Were you pressured, threatened or forced to make the payment?", ["No","Yes","Not sure"], horizontal=True)
    loss_date = st.date_input("Approximate transaction date")
    loss_time = st.time_input("Approximate transaction time")
    confirmed = st.checkbox("I have reviewed the extracted details and confirm they are accurate before generating drafts.")
    submit = st.form_submit_button("Extract details and prepare my case", type="primary", use_container_width=True)
if submit:
    if provider == "anthropic" and not os.getenv("ANTHROPIC_API_KEY"):
        st.error("Claude mode needs ANTHROPIC_API_KEY. Set AI_PROVIDER=mock to use the simulated demo.")
    elif not sms.strip() and not upload:
        st.error("Paste an SMS or upload a screenshot first.")
    else:
        try:
            with st.spinner("Reading the evidence…"):
                mime = upload.type if upload else "image/png"
                record = extract_evidence(sms, upload.getvalue() if upload else None, mime)
            st.session_state["record"] = record.model_dump()
            st.session_state["scam_type"] = scam_type
            st.session_state["coerced"] = coerced
            st.session_state["loss_datetime"] = datetime.combine(loss_date,loss_time).replace(tzinfo=timezone.utc).isoformat()
            st.session_state["confirmed"] = confirmed
        except Exception as e:
            st.error(f"Could not process this evidence: {e}")
if "record" in st.session_state:
    from agents.models import ExtractedRecord
    record = ExtractedRecord.model_validate(st.session_state["record"])
    st.header("3. Review extracted details")
    st.write("Please correct anything that is wrong. Values below are model suggestions, not verified facts.")
    values = {}
    for key, label in [("utr","UTR / transaction reference"),("amount_inr","Amount (INR)"),("txn_datetime","Transaction date and time"),("bank","Bank / payment app"),("payee_handle","Payee UPI ID / handle")]:
        field = getattr(record,key)
        values[key] = st.text_input(label, value="" if field.value is None else str(field.value), help=f"Confidence: {field.confidence:.0%} · Source: {field.source}")
    st.caption("Do not include OTPs, PINs, passwords or card security codes.")
    if st.button("Confirm details and generate drafts", type="primary"):
        from agents.models import ExtractedField, ExtractedRecord
        fixed = {}
        for k,v in values.items():
            original = getattr(record,k)
            fixed[k] = ExtractedField(value=v or None, confidence=1.0 if v else 0.0, source="manual")
        final_record = ExtractedRecord(**fixed)
        final_record.missing_fields = [k for k,v in values.items() if not v]
        try:
            dt = datetime.fromisoformat(st.session_state["loss_datetime"])
            triage = triage_case(final_record,dt,st.session_state["coerced"]=="Yes",st.session_state["scam_type"])
            with st.spinner("Preparing and independently checking your drafts…"):
                drafts = draft_documents(final_record,triage)
                check = check_drafts(drafts,{"record":final_record.model_dump(),"triage":triage.model_dump()})
            st.session_state["drafts"] = drafts.model_dump()
            st.session_state["triage"] = triage.model_dump()
            st.session_state["check"] = check.model_dump()
            st.session_state["case_id"] = "GHA-" + uuid.uuid4().hex[:8].upper()
            st.session_state["confirmed_record"] = final_record.model_dump()
        except Exception as e:
            st.error(f"Draft generation failed: {e}")
if "drafts" in st.session_state:
    st.header("4. Your case pack")
    triage = st.session_state["triage"]
    st.metric("Suggested urgency",triage["urgency"].title())
    st.write(triage["rationale"])
    check = st.session_state["check"]
    if check["passed"]:
        st.success("The independent checker did not find a flagged issue. Please still review every line.")
    else:
        st.warning("The checker found issues. Do not use these drafts until corrected: " + "; ".join(check["problems"]))
    drafts = st.session_state["drafts"]
    with st.expander("1930 call script",expanded=True):
        st.text_area("Editable call script",drafts["call_script"],height=220)
    with st.expander("NCRP complaint field values"):
        st.json(drafts["ncrp_fields"])
    with st.expander("Bank dispute letter"):
        st.text_area("Editable bank letter",drafts["bank_letter"],height=300)
    st.download_button("Download case pack (JSON)",json.dumps({"case_id":st.session_state["case_id"],"record":st.session_state["confirmed_record"],"triage":triage,"drafts":drafts,"checker":check},indent=2,default=str),file_name=f"{st.session_state['case_id']}.json",mime="application/json")
    st.header("5. Follow-up tracker")
    reported = st.date_input("Date you reported the incident",value=datetime.now().date(),key="reported")
    if st.button("Calculate prototype follow-up reminders"):
        base = datetime.combine(reported,datetime.min.time()).replace(tzinfo=timezone.utc)
        dates = calculate_deadlines(base)
        st.write("5-day follow-up:",dates["follow_up_5_day"].date())
        st.write("45-day follow-up:",dates["follow_up_45_day"].date())
        st.caption("These are configurable prototype reminders only, not legal/statutory deadlines.")
st.divider()
st.caption("Golden Hour Assistant · Prototype · Verify current instructions with official authorities. Never pay anyone who promises recovery of lost funds.")
