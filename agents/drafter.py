"""Drafter: writes the three documents from fixed templates (plan #12, issue #14; ADR 009).

Input: the confirmed payment facts + the TriageResult. Output: a DraftPack with the 1930 call
script, the NCRP field values and the bank dispute letter. It also writes the two letters that
step 7 unlocks (restoration claim, escalation letter).

Rules:
- Every sentence that depends on a rule (deadlines, compensation, the FIR threshold for
  restoration, the Ombudsman wait) is filled from rules/rulebook.json through
  tracker.load_rules(). No rule numbers are written in these templates.
- The templates never promise recovery and never ask for an OTP, PIN or fee; every document
  must pass agents/prechecks.check_draft_text before the victim sees it.
- No AI call. ADR 009 chose fixed templates. Letting Claude reword a template (with the
  separate Checker call behind it) stays a possible later option; it is not built.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Optional

from agents.models import DraftPack, TriageResult
from agents.prechecks import fmt_inr
from agents.tracker import load_rules

BANK_SHORT = {"State Bank of India": "SBI", "HDFC Bank": "HDFC", "ICICI Bank": "ICICI", "Axis Bank": "Axis",
              "Kotak Mahindra Bank": "Kotak", "Punjab National Bank": "PNB", "Bank of Baroda": "BoB"}

HI_MONTHS = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
             "नवंबर", "दिसंबर"]


def mask(text: str) -> str:
    """Mask long digit runs (account numbers) to the last 4 digits. UTRs are kept whole."""
    return re.sub(r"\b(?:X|x|\*)*\d{5,11}\b", lambda m: "XXXX" + m.group(0)[-4:], text or "")


def spaced_utr(utr: str) -> str:
    return " ".join(utr[i:i + 4] for i in range(0, len(utr), 4))


def _rules(rules: Optional[dict]) -> dict[str, dict]:
    return rules if rules is not None else load_rules()


def rule_paragraphs(regime: str, amount: int, rules: Optional[dict] = None) -> list[str]:
    """The rulebook sentences for the bank letter, by the regime of the loss date."""
    r = _rules(rules)
    if regime == "from_2027":
        report, resolve = r["bank_report_from_2027"], r["bank_resolution_from_2027"]
        comp = r["compensation_from_2027"]
        out = [f"I am reporting this under the {report['source']}, which ask customers to report a fraud "
               f"to both NCRP/1930 and their bank within {report['value']['days']} {report['value']['kind']} "
               f"days, and ask the bank to resolve the complaint within {resolve['value']['days']} days."]
        c = comp["value"]
        if amount <= c["max_loss_inr"]:
            out.append(f"As my loss is not more than ₹{fmt_inr(c['max_loss_inr'])}, please also consider me for "
                       f"compensation under the same directions ({round(c['share'] * 100)}% of the net loss, "
                       f"up to ₹{fmt_inr(c['cap_inr'])}).")
        return out
    report = r["bank_report_pre_2027"]
    return [f"I am reporting this under the {report['source']}, which asks customers to report an "
            f"unauthorised transaction to their bank within {report['value']['days']} "
            f"{report['value']['kind']} days."]


def call_script_lines(amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
                      coerced: bool, name: str = "", phone: str = "") -> dict[str, list[dict]]:
    """The 1930 call script as tagged lines (say / ask / never), in English and Hindi.

    The Hindi text still needs a check by a Hindi speaker (wireframe 05, Hindi).
    """
    bank_s = BANK_SHORT.get(bank, bank)
    payee_m = mask(payee) if payee else ""
    amt = f"₹{fmt_inr(amount)}"
    en, hi = [], []
    if coerced:
        en.append({"tag": "say", "text": "I was threatened and forced to pay. Please treat this as urgent."})
        hi.append({"tag": "say", "text": "मुझे धमकाकर पैसे देने पर मजबूर किया गया। कृपया इसे ज़रूरी मानें।"})
    en.append({"tag": "say", "text": f"I want to report a cyber fraud. I lost {amt}."})
    hi.append({"tag": "say", "text": f"मैं साइबर धोखाधड़ी की शिकायत करना चाहता/चाहती हूँ। मेरे {amt} गए हैं।"})
    en.append({"tag": "say", "text": f"It was a UPI transfer on {txn_dt.day} {txn_dt:%b %Y} at {txn_dt:%H:%M}."})
    hi.append({"tag": "say", "text": f"यह {txn_dt.day} {HI_MONTHS[txn_dt.month - 1]} {txn_dt.year} को "
                                     f"{txn_dt:%H:%M} बजे UPI ट्रांसफ़र था।"})
    to_en = f", to {payee_m}" if payee_m else ""
    to_hi = f", {payee_m} को" if payee_m else ""
    if utr:
        en.append({"tag": "say", "text": f"UTR number {spaced_utr(utr)}, from {bank_s}{to_en}."})
        hi.append({"tag": "say", "text": f"UTR नंबर {spaced_utr(utr)}, {bank_s} से{to_hi}।"})
    else:
        en.append({"tag": "say", "text": f"I don't have the UTR yet. The money went from {bank_s}{to_en}."})
        hi.append({"tag": "say", "text": f"मेरे पास अभी UTR नंबर नहीं है। पैसा {bank_s} से गया{to_hi}।"})
    if name or phone:
        en.append({"tag": "say", "text": f"My name is {name or '[your name]'}. My phone number is "
                                         f"{phone or '[your phone number]'}."})
        hi.append({"tag": "say", "text": f"मेरा नाम {name or '[आपका नाम]'} है। मेरा फ़ोन नंबर "
                                         f"{phone or '[आपका फ़ोन नंबर]'} है।"})
    en.append({"tag": "ask", "text": "Please put a hold on this money and give me the acknowledgement number."})
    hi.append({"tag": "ask", "text": "कृपया इस पैसे पर रोक लगाएँ और मुझे पावती नंबर दें।"})
    en.append({"tag": "never", "text": "Never share your OTP, PIN or card number on this call."})
    hi.append({"tag": "never", "text": "इस कॉल पर कभी भी अपना OTP, PIN या कार्ड नंबर न बताएँ।"})
    return {"en": en, "hi": hi}


def draft(name: str, phone: str, amount: int, utr: str, txn_dt: datetime, bank: str, payee: str,
          tri: TriageResult, story: str, ack: Optional[str] = None, account_last4: str = "",
          rules: Optional[dict] = None) -> DraftPack:
    """Fill the three templates. `rules` defaults to rules/rulebook.json."""
    when = txn_dt.strftime("%d %B %Y at %I:%M %p")
    payee_m = mask(payee)
    amt = fmt_inr(amount)
    utr_txt = utr or "not yet known"
    lines = call_script_lines(amount, utr, txn_dt, bank, payee, tri.coerced, name, phone)
    script = "\n".join(f"{x['tag'].upper()}: {x['text']}" for x in lines["en"])
    ncrp = {
        "Category": "Online Financial Fraud",
        "Sub-category": "UPI related frauds",
        "Amount lost (₹)": amt,
        "Date and time of transaction": txn_dt.strftime("%d/%m/%Y %H:%M"),
        "Bank / wallet of victim": bank,
        "Transaction ID / UTR": utr or "Not yet known (ask your bank)",
        "Suspect UPI ID / account": payee_m or "Not known",
        "1930 acknowledgement number": ack or "",
        "Description": (story.strip() + " " if story.strip() else f"I was cheated through: {tri.scam_type}. ")
                       + ("I was threatened and forced to pay. " if tri.coerced else "")
                       + f"₹{amt} was debited from my {bank} account on {when} (UTR {utr_txt}).",
    }
    rule_lines: list[str] = []
    for para in rule_paragraphs(tri.regime, amount, rules):
        rule_lines += [para, ""]
    letter = "\n".join([
        "To",
        f"The Branch Manager, {bank}",
        "",
        f"Subject: Report of an unauthorised / fraudulent UPI transaction of ₹{amt} (UTR {utr_txt})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {when}, ₹{amt} was debited from my account through UPI (UTR {utr_txt}) "
        f"to {payee_m or 'an account I do not know'}. This was a fraud ({tri.scam_type}).",
        "",
        "I have reported it on the national cyber-crime helpline 1930. "
        f"Acknowledgement number: {ack or '[add the 14-digit number from the SMS]'}.",
        "",
        *rule_lines,
        "I request you to:",
        "1. record this as a fraudulent transaction from today's date;",
        "2. block further debits and help put a hold on the money in the receiving account;",
        "3. tell me the reference number for this complaint and how long it will take to resolve.",
        "",
        "Yours faithfully,",
        f"{name or '[your name]'}",
        f"Phone: {phone or '[your phone number]'}",
        f"Account: {'XXXX' + account_last4 if account_last4 else '[last 4 digits only]'}",
    ])
    return DraftPack(call_script=script, ncrp_fields=ncrp, bank_letter=letter)


def restoration_claim(name: str, amount: int, utr: str, bank: str, ack: str, today: date,
                      rules: Optional[dict] = None) -> str:
    rule = _rules(rules)["restoration_fir_threshold"]
    limit = rule["value"]["no_fir_up_to_inr"]
    fir = (f"My loss is up to ₹{fmt_inr(limit)}, so this restoration needs no FIR." if amount <= limit else
           f"My loss is above ₹{fmt_inr(limit)}, so this restoration is linked to an FIR.")
    return "\n".join([
        "To",
        "The Station House Officer, Cyber Crime Police Station",
        "",
        f"Subject: Request to restore money put on hold, 1930 acknowledgement {ack}",
        "",
        "Dear Sir or Madam,",
        "",
        f"I reported a UPI fraud of ₹{fmt_inr(amount)} (UTR {utr or 'not yet known'}) from my {bank} account "
        f"on the national helpline 1930 (acknowledgement {ack}).",
        "",
        "If any part of this money is on hold in a receiving account, I request you to order its "
        f"restoration to my account, following the {rule['source']}. {fir}",
        "",
        "I can share my bank statement and identity proof when asked.",
        "",
        f"Date: {today:%d %B %Y}",
        "Yours faithfully,",
        f"{name or '[your name]'}",
    ])


def escalation_letter(name: str, amount: int, utr: str, bank: str, ack: str, reported_on: date,
                      rules: Optional[dict] = None) -> str:
    rule = _rules(rules)["ombudsman_after_30_days"]
    return "\n".join([
        "To",
        f"The Principal Nodal Officer, {bank}",
        "",
        f"Subject: No reply to my fraud complaint of {reported_on:%d %B %Y} (UTR {utr or 'not yet known'})",
        "",
        "Dear Sir or Madam,",
        "",
        f"On {reported_on:%d %B %Y} I reported a fraudulent UPI debit of ₹{fmt_inr(amount)} from my account "
        f"(1930 acknowledgement {ack}). I have not received a resolution.",
        "",
        "Please resolve my complaint and tell me its status in writing. The "
        f"{rule['source']} lets me complain to the RBI Ombudsman at cms.rbi.org.in if the bank does not reply "
        f"within {rule['value']['days']} days or the reply is not satisfactory. If I do not hear from you, "
        "I will do so.",
        "",
        "Yours faithfully,",
        f"{name or '[your name]'}",
    ])
