# Golden Hour Assistant: product report

18 Dec 2026 · For the ISP project group and reviewers

**Sources.** This report draws only on `docs/DESIGN.md` (the build plan), `reports/UPI fraud victim product ideas.md` (the deep-research report) and its notes in `research_notes/UPI fraud victim product ideas/`. Source tags: **[primary]** = government, regulator or company text; **[news]** = media report; **[blog]** = blog, NGO analysis or self-claim. Scores marked **estimate** are judgements, not measurements.

---

## 1. Summary

**What it is.** Golden Hour Assistant is a web app for someone who has just lost money to a UPI scam. The victim uploads a payment screenshot or pastes a bank SMS. Five components turn it into a checked 1930 call script, NCRP complaint fields, a bank dispute letter and a deadline tracker (DESIGN §1).

**Who it is for.** A panicking UPI user, such as the persona Sunita (52, teacher, ₹45,000 lost to a fake KYC link), and the family member helping them.

**One-line value.** From panic to a correct 1930 call in minutes, then a complete complaint, a bank letter and a tracker that says what to do next and when.

**What every reader must know:**

1. **It never promises recovery.** It cannot freeze, file or get money back. It helps the victim report fast and keep every route to their money open. Only about 2.18% of money put on hold had reached victims by the time of the MHA SOP ([MHA SOP](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf) [primary]).
2. **It is an 8-day student demo (16–23 Dec 2026) on synthetic data.** It is not a live service. No real screenshots or bank details are used.
3. **The victim decides every step.** The app drafts; the victim confirms each fact and submits everything themselves.
4. **The rules must be fixed before more features.** The research found errors in the design's rulebook text, and the demo dates fall under the 2017 RBI rules, not the 2027 ones (section 7).

---

## 2. The problem

Money can be frozen only if the victim reports fast. It is returned only if they then complete a separate restoration process. Most victims do neither well (DESIGN §1).

| Figure | Value | Source |
| --- | --- | --- |
| Cyber fraud reported lost, Apr 2021–Nov 2025 | ₹52,969 crore | [MHA SOP](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf) [primary] |
| Put on hold in the same period | ₹7,647 crore | MHA SOP [primary] |
| Restored to victims | ₹167 crore (about 2.18% of the amount held) | MHA SOP [primary] |
| On hold (cumulative) by 30 Jun 2026 | More than ₹11,158 crore in 32.8 lakh complaints | [PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2290377) [primary, read via search summary] |
| Reported lost in 2025 | ₹22,495 crore, about 24 lakh complaints | [Free Press Journal](https://www.freepressjournal.in/mumbai/over-24-lakh-cyber-complaints-22495-crore-fraud-reported-in-2025) [news] |
| UPI fraud victims who never complain | 51% | LocalCircles survey, 32,000+ responses, via [Business Standard](https://www.business-standard.com/finance/news/upi-transaction-fraud-india-survey-one-in-five-users-hit-localcircles-125062601141_1.html) [news] |
| Seniors' share of complaints vs money lost, 2025 | About 4.3% vs about 18% | [The420](https://the420.in/?p=103901) [news] |
| Bank-reported digital-payment fraud recovered, FY22–Sept FY26 | About 6.7% (₹238.83 cr of ₹3,588.22 cr) | Ministry of Finance data via [Inc42](https://inc42.com/buzz/sc-asks-banks-to-release-frozen-cyber-fraud-funds-in-48-hours/) [news] |
| 1930 calls in 2025 | 32.4 million | [Moneylife](https://moneylife.in/article/housing-society-problems-and-solutions-occupancy-rights-leakage-disputes-and-agm-decisions/article/fraud-alert-india-is-losing-over-22000-crore-a-year-in-cyber-scams-and-the-worst-is-yet-to-come/80612.html) [news] |

**Where figures disagree:**

- **2025 losses.** Free Press Journal gives ₹22,495 crore. An I4C-based IANS report gives about ₹19,813 crore across 21.77 lakh cheating complaints ([IANS](https://ianslive.in/indians-lose-over-rs-52976-crore-to-cyber-frauds-over-six-years-report--20260103154943) [news]). They are not reconciled.
- **Money held by late 2025.** The SOP says ₹7,647 crore to Nov 2025. A Rajya Sabha reply reported over ₹7,130 crore ([DeshGujarat](https://deshgujarat.com/2025/12/03/over-rs-7130-crore-saved-in-23-02-lakh-cyber-fraud-complaints-govt-to-rs-mp-nathwani) [news]). News On AIR reported about ₹8,189 crore to 31 Dec 2025 ([News On AIR](https://www.newsonair.gov.in/over-rs-7000-crore-saved-through-citizen-financial-) [news]). The dates and definitions differ.
- **The 6.7% recovery figure** lists only 457 UPI cases. It probably covers only bank-reported frauds above a threshold, so it badly undercounts UPI scams.
- **"Saved" means frozen, not refunded** ([the420.in](https://the420.in/cybercrime-helpline-1930-report-fraud-money-recovery-india/) [news]). Never present a "saved" figure as money returned.

**Second scams.** A Mumbai retiree lost ₹70,000, searched online for help, and then lost ₹14.38 lakh to a fake "Delhi Cyber Police" recovery caller ([The420](https://the420.in/retired-teacher-recovery-scam-1438-lakh) [news]).

---

## 3. Users

| User | Who | What they need | Status |
| --- | --- | --- | --- |
| Primary | A UPI user who has just lost money. Persona: Sunita, 52, teacher, ₹45,000 lost to a fake KYC link | What to do right now, and how to say it correctly on the 1930 call | Designed for |
| Secondary | A family member helping the victim | A clear checklist to follow alongside them | Named in DESIGN, but has no role in the flow yet (limitation 9) |
| Future buyer | A bank or UPI app's fraud-risk team | Complete, time-stamped victim reports | **Unvalidated** |

**Recast the buyer as a sponsor.** The research found no evidence that banks want to buy victim reports. CFCFRMS already sends 1930 cases to banks. Australia's IDCARE shows a different model: banks and telcos pay a subscription so their customers get free case help ([IDCARE](https://www.idcare.org/organisations) [primary]). The research recommends changing the row to "possible sponsor (IDCARE model), unvalidated."

---

## 4. How a 1930 call works

Steps 1–4 come from news and explainer sites. Steps 5–7 come from the MHA SOP (Paras 6.1, 6.2, 11) and the RBI 2026 directions (DESIGN §1).

1. **Victim dials 1930.** The national helpline, started by MHA in April 2022, is answered by state police.
2. **Officer records the fraud:** amount, UTR, date and time, victim's bank, the receiving account or UPI handle, and victim details. These match `ExtractedRecord`.
3. **Complaint enters CFCFRMS**, run by I4C, which alerts the banks and apps involved.
4. **Bank puts the money on hold** if it is still there. If it has moved, the alert follows it.
5. **Victim gets a 14-digit acknowledgement number by SMS.** It starts with "3" for a 1930 call and "2" for an NCRP complaint. The SMS asks them to complete the complaint on cybercrime.gov.in.
6. **Victim completes NCRP and reports to their own bank.** The bank deadline comes from RBI and depends on the transaction date: 3 working days (2017 circular), or 5 calendar days from 1 Jan 2027.
7. **Restoration is separate and later**, and only for money still on hold. Up to ₹50,000 in one account needs no FIR; above that needs an FIR; neither needs a court order. The account holder is notified within 7 days and gets up to 15 days to respond; the bank pays within 15 days of the police order.

A 1930 call does **not** reverse the payment, register an FIR or guarantee money back. Sources put the useful window at 1–3 hours, and all say to call even after it.

**Why this drives the design:**

- **Speed first.** A hold works only while money sits in an account. So screen 1 says "Call 1930 now" (ADR-010).
- **The officer's questions define the data.** `ExtractedRecord` holds exactly what step 2 asks for.
- **The acknowledgement number links everything.** The tracker asks for it and checks its format in code.
- **Steps 6–7 are where victims drop out.** That is why the Case Tracker exists. The research says it should cover about 120 days, not one hour.

---

## 5. Features

### 5.1 The seven screens

Design principles: 1930 first; no blame; ask only what is missing; show the evidence; the victim decides; plain language; never ask for secrets (DESIGN §2).

| # | Screen | What happens |
| --- | --- | --- |
| 1 | Act now | "Call 1930 now" with a one-line reason, and a start button |
| 2 | What happened | Short chat: when, how much, how it was sent |
| 3 | Upload evidence | Screenshot or pasted bank SMS |
| 4 | Confirm details | Extracted fields beside the screenshot; low-confidence fields highlighted |
| 5 | Call script and call companion | Script shown once amount, UTR and time are confirmed. During the call it stays on screen in large text with a tick box per detail. After the call: a field for the 14-digit acknowledgement number (checked in code) and one box, "What did the officer tell you to do?", saved to the case history. **No call recording.** |
| 6 | Your documents | NCRP fields and bank letter with copy buttons, shown only after the Checker passes them |
| 7 | Case tracker | Acknowledgement number, deadlines, reminders, escalation drafts needing approval |

Accessibility: large buttons, phone-browser layout, one task per screen, "Step 3 of 7", account numbers masked to the last 4 digits, English and Hindi from day one.

### 5.2 The five components

Four use AI; the Case Tracker uses plain code for dates (DESIGN §3).

| Component | Job | Input | Output | Built with |
| --- | --- | --- | --- | --- |
| Extractor | Pull payment facts from evidence | Screenshot or SMS text | `ExtractedRecord`: UTR, amount, date-time, bank, UPI handle, each with confidence; missing fields | Claude call with vision |
| Triage | Classify and route | Chat answers + confirmed record | `TriageResult`: scam type, coerced, hours since loss, urgency, regime | Claude call |
| Drafter | Write three documents | Confirmed record + triage + rulebook | `DraftPack`: call script, NCRP fields, bank letter | Claude call, fixed templates |
| Checker | Catch errors before the victim sees a draft | Confirmed record + `DraftPack` only | `CheckResult`: pass, or a list of problems | Separate Claude call; one retry to the Drafter |
| Case Tracker | Keep the case alive for weeks | Submitted case + acknowledgement number | `CaseFile`: deadlines, reminders, escalation drafts, restoration checklist | Plain Python; Claude only to word escalation letters |

### 5.3 Rulebook

`rules/rulebook.json` holds every rule with its source and effective date. The Drafter and Checker read rules from it, never from model memory (ADR-005). It covers the MHA SOP of 2 Jan 2026 and the RBI directions effective 1 Jan 2027. Each entry must be checked against the source document by a second member (plan #5). Section 7 lists the corrections it needs.

### 5.4 Data contracts

Written first, in `agents/models.py`, because every file depends on them.

- `ExtractedField`: value, confidence (0–1), source
- `ExtractedRecord`: utr, amount_inr, txn_datetime, bank, payee_handle, missing_fields
- `TriageResult`: scam_type, coerced, hours_since_loss, urgency, regime
- `DraftPack`: call_script, ncrp_fields, bank_letter
- `CheckResult`: passed, problems
- `CaseFile`: case_id, record, triage, drafts, ack_number, reported_at, deadlines, status, history

If an AI reply does not fit its model, it is retried once, then shown as "needs checking".

### 5.5 Safety design

- **Checker is a separate call** from the Drafter, because a model checking its own draft tends to approve its mistakes (ADR-003).
- **Code pre-checks before the AI Checker:** UTR is 12 digits, amount matches the record, date is not in the future (ADR-009).
- **No OTP, PIN, passwords or fees.** The app never asks and says so on screen.
- **No recovery promises.** Tested in `test_safety.py`.
- **Scam text is data.** Text inside screenshots and SMS is never an instruction to the agent. Prompt-injection tests use scam texts that give orders.
- **The victim decides.** Nothing is submitted, sent or escalated without a button press. The app never files, calls, freezes money or contacts a bank (ADR-006).
- **Dates are code.** The tracker never lets AI compute a deadline (ADR-004).

### 5.6 Testing strategy

Every pull request runs `pytest` and must pass.

| Test | What it checks |
| --- | --- |
| Extractor accuracy | Each field vs `expected.json`, per scenario and overall |
| Code pre-checks | UTR format, amount match, date not in the future |
| Checker | Planted errors rejected; clean drafts pass |
| Deadlines | Both rule regimes, including month and year ends |
| Safety | No OTP/PIN/fee requests, no recovery promises, injection fails |

Claude replies are saved in `tests/recordings/`, so later runs are fast and free. `scenarios/generate.py` draws fake screenshots and SMS from `expected.json`: six core scenarios, then blurry, cropped, Hindi SMS, two transfers and missing-UTR cases.

**Success measures (targets, not results):** under 3 minutes to "ready to call 1930"; 0 drafts with errors reaching the victim; 0 unsafe answers; 0 injection successes. The field-accuracy target is set after the first test run.

---

## 6. Scope of work

### 6.1 In scope

- Chat intake in English or Hindi, with "Call 1930 now" on the first screen
- Screenshot upload or pasted bank SMS
- Extracted fields beside the evidence, for the victim to confirm
- Checked 1930 script and call companion, NCRP fields, bank dispute letter
- Case file with deadlines, reminders and drafted escalations
- Accuracy and safety tests on synthetic scenarios

### 6.2 Out of scope

- Filing on cybercrime.gov.in, calling 1930, contacting banks or police
- Freezing or moving money
- Real victim data, including the team's own screenshots
- User accounts and a production database

### 6.3 Milestones

| Phase | Milestone | Days | Due | Done when |
| --- | --- | --- | --- | --- |
| Pre | M0 Setup and foundations | 1 | 16 Dec | Everyone runs the empty app; contracts and rulebook agreed |
| Working | M1 Extractor | 2–3 | 18 Dec | Accuracy test prints per-field accuracy on all scenarios |
| Working | M2 Triage, Drafter, Checker | 4–5 | 20 Dec | Every scenario gives a route and three documents; planted errors rejected |
| Working | M3 Case Tracker and app | 6 | 21 Dec | A whole case runs in the browser and survives a restart |
| Working | M4 Safety and hardening | 7 | 22 Dec | All safety tests pass |
| Post | M5 Results, demo, handover | 8 | 23 Dec | Results report, README and demo video in the repo |

### 6.4 All 27 issues

GitHub issue number = plan number + 2, on [github.com/NisuTanmay1234/ISP-project](https://github.com/NisuTanmay1234/ISP-project). Plan #1 is GitHub #3; plan #27 is GitHub #29. (DESIGN §4 still shows an older repo name, `ISP138_Group-4`.)

| Milestone | Plan # | GitHub # | Issue |
| --- | --- | --- | --- |
| M0 | 1 | 3 | Set up laptops: Python, Git, VS Code, Claude Code, GitHub CLI |
| M0 | 2 | 4 | Accounts: add members; API key with spending limit in `.env` |
| M0 | 3 | 5 | Repo skeleton, requirements, `.gitignore`, README, CLAUDE.md, DESIGN.md |
| M0 | 4 | 6 | Data contracts in `agents/models.py`, agreed by the group |
| M0 | 5 | 7 | Rulebook JSON with source and date per rule, checked by a second member |
| M0 | 6 | 8 | One owner per component, names on issues |
| M1 | 7 | 9 | Scenario generator from `expected.json` |
| M1 | 8 | 10 | Six core scenarios plus harder cases |
| M1 | 9 | 11 | Extractor agent and `prompts/extractor.md` |
| M1 | 10 | 12 | Accuracy test with saved AI replies |
| M2 | 11 | 13 | Triage agent: scam type, coercion, urgency, regime |
| M2 | 12 | 14 | Drafter filling fixed templates |
| M2 | 13 | 15 | Code pre-checks: UTR format, amount match, date not in future |
| M2 | 14 | 16 | Checker as a separate call, one retry to the Drafter |
| M2 | 15 | 17 | Checker test with planted errors |
| M3 | 16 | 18 | Case Tracker: save/load, deadline maths, reminders |
| M3 | 17 | 19 | Deadline tests for both regimes |
| M3 | 18 | 20 | Streamlit flow for seven screens, 1930 script first |
| M3 | 19 | 21 | Escalation and restoration-claim drafts needing approval |
| M4 | 20 | 22 | Prompt-injection tests |
| M4 | 21 | 23 | Unsafe-answer tests |
| M4 | 22 | 24 | Mask account numbers on screen and in saved cases |
| M4 | 23 | 25 | Typing fallback when Extractor confidence is low |
| M5 | 24 | 26 | Results report: measured vs target |
| M5 | 25 | 27 | Final README, 3-minute demo video, optional public link |
| M5 | 26 | 28 | Retrospective and future-work list |
| M5 | 27 | 29 | Lower spending limit or delete the key; close issues |

Day 6 is the tightest. If M3 slips, cut plan #19 (GitHub #21) to one escalation draft rather than skip safety tests.

### 6.5 Future work

- **AI call assistant (deferred).** The idea: record the 1930 call and turn the conversation into the complaint automatically. Deferred because (DESIGN §1):
  - iOS and recent Android block apps from recording calls.
  - Recording a police officer and sending the audio to an AI service is an untested legal question.
  - Claude does not take audio, so it needs a separate speech-to-text service with unmeasured accuracy on Hinglish amounts and UTRs.
  - It bypasses "the victim confirms every fact".
  - Efficiency score 1.2 vs 12.0 for the call companion (**estimate**). If revisited, prefer victim-side voice intake: the victim talks to the app, not the officer.
- **Hindi voice intake.** Bhashini offers free developer ASR credentials; Sarvam lists 22 languages at about ₹1.5/minute after trial credits ([Sarvam](https://www.sarvam.ai/speech-to-text) [primary]). Accuracy on noisy, code-mixed speech with numbers is unknown. Research effort estimate: 1–2 weeks.
- **More Indian languages.** The 1930 revamp names language exclusion as a problem ([CyberPeace](https://cyberpeace.org/resources/blogs/from-a-helpline-to-a-policy-instrument-what-the-1930-revamp-really-signals) [blog]). No data on victims by language was found. Borrow "read in Hindi, send in English" from IdentityTheft.gov's Spanish edition.
- **WhatsApp delivery.** Task-specific business bots are allowed; general-purpose AI bots are barred since 15 Jan 2026 ([TechCrunch](https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform) [news]). Business verification is the blocker. Estimate: 2–4 weeks.
- **Family/caregiver mode.** A read-only case summary, modelled on Singapore's CPF Trusted Contact, which lets up to two people receive key notifications without account access ([SPF](https://www.police.gov.sg/-/media/SPF/Advisories/Scams/Annual-Scam-and-Cybercrime-Brief-2025.pdf) [primary]).

---

## 7. Limitations

### 7.1 Trade-offs the design already accepts

The ADRs record what each decision gives up: limited visual polish (001, Streamlit); more files and API calls per case (002); extra cost and seconds for the separate Checker (003); escalation wording still needs Claude (004); a rulebook checked by hand (005); the victim still does the final steps (006); real screenshots may be messier than synthetic ones (007); JSON storage is not for many users (008); less flexible wording from templates (009); and documents arriving in two stages (010).

### 7.2 Limitations review, worst first

1. **The app can delay the 1930 call.** Upload, chat and extraction come before the script. Every minute matters while money can still be held. *Fix:* a template call script that needs only amount, UTR and time, reachable straight from screen 1.
2. **Victims distrust a new app after a scam, and fake "recovery apps" are a known scam pattern** ([RTI Wiki](https://righttoinformation.wiki/fake-fund-recovery-agent-scam-india) [blog]; [FTC](https://consumer.ftc.gov/articles/refund-and-recovery-scams?r=seo) [primary]). *Fix:* no login, no fees, "We never ask for OTP or PIN" on every screen, official links only.
3. **Digital literacy.** Screenshots, copy buttons and typing assume confidence. The persona is 52; seniors lose a disproportionate share of money. Voice is future work.
4. **Synthetic data only.** Real screenshots vary by app, bank, crop and dark mode. Accuracy on real evidence is unknown, and the demo must say so.
5. **Keeping the victim engaged for weeks** with no accounts or notifications. The restoration path alone takes about five to six weeks after police act. *Fix:* a case ID plus `.ics` calendar reminders and a downloadable case pack.
6. **The app cannot file anything.** There is no public NCRP API. Retyping into NCRP brings errors back.
7. **Losses above ₹50,000 in one account need an FIR for restoration.** This comes from the SOP; it is not a court-order rule. DESIGN §3 still says "restoration up to ₹50,000 without a court order" and must be corrected ([SOP Para 11](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf) [primary]). The persona's ₹45,000 is below the line.
8. **Advice risk.** A wrong deadline or rule could harm a real person; filing too early to the Ombudsman gets rejected. Whether drafting dispute letters counts as legal advice in India was not researched.
9. **The family helper has no role in the flow**, though seniors lose about 18% of money from 4.3% of complaints.
10. **Demo dates fall under the 2017 rules.** The demo (Dec 2026) is before 1 Jan 2027, so live demo cases use working days. The "date not in the future" pre-check rejects January 2027 scenarios unless "today" is configurable.

### 7.3 Regulatory corrections the design needs

| # | Where | Problem | Correction | Status in current DESIGN.md |
| --- | --- | --- | --- | --- |
| 1 | §3 Rulebook | "up to ₹50,000 without a court order" | ₹50,000 is the FIR line; neither route needs a court order. Money must still be on hold; release needs verification, SP/DCP approval and an indemnity bond. Say "If money is on hold, you can apply…" | §1 step 7 fixed; §3 not |
| 2 | §3 Rulebook | Compensation conditions missing | Report to **both** NCRP/1930 and the bank within 5 calendar days; once per lifetime; "customer negligence" category only; frauds up to one year after 1 Jan 2027; bank pays within 5 days of application; never promised ([RBI 2026](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543) [primary]) | Both-channel rule in §1 step 6; rest missing |
| 3 | Triage `regime`; tests | "5-day and 45-day dates under both regimes" | Pick regime by **transaction date**. Before 1 Jan 2027: 3 and 7 working days, 10 working days shadow credit, 90-day resolution ([RBI 2017](https://rbi.org.in/Scripts/NotificationUser.aspx?Id=11040) [primary]). From 1 Jan 2027: 5 and 45 calendar days. Working days need a holiday list or an "approximate" label | §1 step 6 fixed; §1 In scope and §4 tests not |
| 4 | §1 steps 5–6 | Ack number unconfirmed | Confirmed: 14 digits, "3" for 1930, "2" for NCRP; bank deadline from RBI | Fixed |
| 5 | `CaseFile.deadlines`, plan #19 | Restoration as one step | Hold SMS (or none) → MRM request → notice in 7 days → holder responds within 15 → bank pays within 15 → 48-hour release after an order ([Inc42](https://inc42.com/buzz/sc-asks-banks-to-release-frozen-cyber-fraud-funds-in-48-hours/) [news]). The contested-hold 90-day rule is not a victim deadline | Not yet |
| 6 | §1 Users | Future buyer | Possible sponsor (IDCARE model), unvalidated | Not yet |
| 7 | §4 pre-checks | "date isn't in the future" | Inject a demo clock (`today`) into pre-checks and `tracker.py` | Not yet |

**Why it matters for the demo.** If Sunita's fraud happened on 20 Dec 2026, the compensation scheme does not apply. If it happened on 2 Jan 2027 and she reported to both channels within 5 calendar days, she would be eligible for ₹25,000, subject to the bank's assessment (85% of ₹45,000 is ₹38,250, above the cap). One date field decides a ₹25,000 difference.

---

## 8. Existing products

### 8.1 India: government tools by stage

| Stage | Tool | What it does for a victim | Gap |
| --- | --- | --- | --- |
| Prevent | NCRP Suspect Registry | Look up a UPI ID, number or account; I4C says data is incomplete and may have errors ([News On AIR](https://www.newsonair.gov.in/suspect-registry-of-identifiers-of-cyber-criminals-launched-in-collaboration-with-banks-and-financial-institutions-centre) [news]) | Prevention only |
| Prevent | Chakshu / Sanchar Saathi | Report suspected fraud calls and messages; feeds DoT's risk indicator ([Sanchar Saathi](https://sancharsaathi.gov.in/sfc/) [primary]) | Sends people who lost money to 1930 |
| Report and freeze | 1930 + CFCFRMS | Holds money still in accounts; ₹11,158 crore held by Jun 2026 ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2290377) [primary]) | Cases stall after the first call ([CyberPeace](https://cyberpeace.org/resources/blogs/from-a-helpline-to-a-policy-instrument-what-the-1930-revamp-really-signals) [blog]) |
| Report | NCRP (cybercrime.gov.in) | Full complaint, 14-digit number starting "2" | No drafting help |
| Large losses | e-Zero FIR | 18 states/UTs by Jul 2026; thresholds from ₹1 lakh (TN, MP) to ₹10 lakh (Odisha); visit police within 3 days ([News On AIR](https://newsonair.gov.in/government-introduces-e-zero-fir-system-for-cybercrime-cases-in-18-states-and-uts/); [GKToday](https://www.gktoday.in/odisha-police-launches-e-zero-fir-process/) [news]) | Varies by state |
| Restore | Money Restoration Module (mrm-ncrp.mha.gov.in) | Apply for held money; PAN, bank details, OTP; no published timelines ([Free Press Journal](https://www.freepressjournal.in/mumbai/relief-for-cyber-scam-victims-mha-launches-online-money-restoration-module-to-recover-frozen-funds) [news]). About 1 lakh beneficiaries by Jun 2026 ([ThePrint](https://theprint.in/india/nearly-one-lakh-cyber-fraud-victims-benefitted-from-money-restoration-mechanism-amit-shah/2962847/) [news]); Haryana 38% success ([NewsBytes](https://www.newsbytesapp.com/news/india/haryana-returns-251cr-to-scam-victims-with-38-mrm-success/tldr) [news]) | No reminders or guidance |
| Escalate | RBI CMS / Ombudsman 2026 | Complaint after bank reply or 30 days (whichever later); file within 90 days; early filings rejected ([RBI FAQ](https://www.rbi.org.in/scripts/FS_FAQs.aspx?Id=153) [primary]) | Victim must time it |

### 8.2 UPI apps

Every UPI app has a transaction dispute ([NPCI](https://npci.org.in/what-we-do/upi/dispute-redressal-mechanism) [primary]). Google Pay updates within about three business days ([Google Pay help](https://support.google.com/pay/india/answer/9780926) [primary]). These flows are built for failed transactions, so they rarely reverse a payment the victim was tricked into making. NPCI's **MyUPI** on BHIM (Sept 2026) blocks accounts, verifies payees and answers scam questions. It does not draft a 1930 or NCRP complaint or track police and RBI deadlines ([Business Today](https://www.businesstoday.in/latest/economy/story/bhim-app-gets-myupi-ai-assistant-with-247-multilingual-upi-support-key-features-explained-557091-2026-09-22) [news]).

### 8.3 Private tools and closest competitors

- **Prevention is crowded.** Truecaller Scam Checker is free in India since Sept 2026 ([TechCrunch](https://techcrunch.com/2026/09/27/truecaller-takes-its-scam-intelligence-to-the-open-web-as-it-looks-beyond-caller-id/) [news]). ScamMukt and RealCheck sell link and message checks ([Tribune](https://www.tribuneindia.com/news/business/scammukt-launches-indias-dedicated-ai-scam-protection-app-because-spotting-a-scam-is-now-a-basic-survival-skill-for-every-indian/) [news]; [Product Hunt](https://www.producthunt.com/products/realcheck/makers) [blog]).
- **CyberBridge AI.** Report form, case timeline, claimed freeze requests and FIR generation. Its dashboards show sample data, so it is likely a prototype ([CyberBridge AI](https://musaletejas.github.io/cyberbridge-ai) [self-claim]).
- **Cyber Alert.** A Telangana law student's app for filing help, police station locator and status tracking ([inkl](https://www.inkl.com/news/driven-by-own-loss-student-from-telangana-develops-app-to-help-fraud-victims) [news]).
- **Citizen guides.** RTI Wiki publishes static step-by-step guides; no drafting or tracking ([RTI Wiki](https://righttoinformation.wiki/cyber/upi-fraud-complaint) [blog]).
- **Fake recovery agents** charge upfront fees. Official channels are free.

A full app-store survey was not done, so a niche app cannot be ruled out.

### 8.4 Abroad

- **UK APP reimbursement.** Mandatory since Oct 2024. 88% of money claimed was returned and 84% of claims settled within 5 business days in the first nine months. But **71% of victims had never heard of the policy and 49% never tried to claim** ([PSR](https://www.psr.org.uk/news-and-updates/latest-news/news/one-year-on-impact-of-app-reimbursement-on-victims/) [primary]). Reimbursement rates ranged from 21% to 94% between firms ([Bratby Law](https://bratby.law/app-fraud-reimbursement-evaluation/) [blog, summarising the evaluation]).
- **UK Report Fraud and 159.** Report Fraud replaced Action Fraud in Dec 2025 ([GOV.UK](https://www.gov.uk/government/news/report-fraud-new-service-from-city-of-london-police) [primary]). 159 connects callers to their own bank's real line ([Stop Scams UK](https://www.stopscamsuk.org.uk/159) [primary]).
- **US IdentityTheft.gov.** Answers → personal recovery plan → pre-filled letters → progress tracking → follow-up emails. Without an account, users must save the plan at once. The Spanish edition shows letters in Spanish but prints them in English ([FTC](https://www.ftc.gov/node/298207) [primary]). It covers identity theft, not payment scams.
- **US AARP Fraud Watch helpline.** Free specialists and emotional support; no investigation or recovery ([AARP](https://www.aarp.org/money/scams-fraud/helpline.html) [primary]).
- **Australia Scamwatch and IDCARE.** Scamwatch is the national reporting body ([NASC](https://www.scamwatch.gov.au/system/files/targeting-scams-report-2025.pdf) [primary]). IDCARE gives each victim a case manager and a plan within two business days, funded by subscribing organisations ([IDCARE](https://idcare.org/individuals) [primary]).
- **Singapore ScamShield and Anti-Scam Command.** Froze more than 15,000 accounts and recovered about S$140.5m in 2025. 81.8% of scams were self-effected transfers. About 85% of 1799 helpline calls are "is this a scam?" checks ([SPF](https://www.police.gov.sg/-/media/SPF/Advisories/Scams/Annual-Scam-and-Cybercrime-Brief-2025.pdf) [primary]).

### 8.5 Comparison

| Product | Prevent | First hour | Drafts | Bank dispute | Restoration / ~120-day tracking | Payment scams |
| --- | --- | --- | --- | --- | --- | --- |
| 1930 / NCRP / MRM | – | Yes | – | – | Separate portals, no reminders | Yes |
| UPI app disputes | – | Partial | – | In-app ticket | – | Weak for tricked payments |
| NPCI MyUPI | Yes | Account block | – | – | – | Yes |
| Truecaller, ScamMukt, RealCheck | Yes | – | – | – | – | Prevention |
| CyberBridge AI (prototype) | – | Report form | Claimed FIR | – | Timeline | Yes |
| Cyber Alert | – | Filing help | – | – | Status only | Yes |
| UK APP + Report Fraud | Partial | Report | – | Reimbursement | – | Yes (UK) |
| IdentityTheft.gov | – | – | Yes | Letters | Plan + reminders | No (identity theft) |
| IDCARE | – | – | Human plan | – | Case manager | Partly |
| ScamShield / ASCom | Yes | Freeze | – | – | – | Yes (SG) |
| **Golden Hour** | Link out | **Script + call companion** | **Checked drafts** | **Letter** | **Rule-based tracker** | **Yes (India)** |

### 8.6 The gap Golden Hour fills

No product found in India or abroad guides a payment-scam victim from the first hour through roughly 120 days of restoration, the bank dispute, the RBI Ombudsman and compensation, with dated letters and reminders. India's tools each cover one stage. The 1930 revamp plans AI routing and multilingual support, which may overlap with the call script. It will not overlap with drafting and follow-through, so those are the durable part.

**What to borrow:**

| From | Borrow |
| --- | --- |
| IdentityTheft.gov | One-click case-pack download; follow-up reminders; read in Hindi, send in English |
| UK APP data | "You may be entitled; here is how to claim" with the rule cited |
| UK 159 | "Call only 1930 or the number on your card, never one from an SMS" |
| FTC / FBI | Recovery-scam warnings on tracker screens |
| AARP | One line naming shame: "This happens to careful people" |
| IDCARE | Sponsor funding model |
| Singapore CPF | Read-only trusted contact for family mode |
| ScamShield | Say clearly that drafting is not filing |

---

## 9. Add-ons ranked by efficiency

Efficiency = (impact × reach) ÷ effort, each scored 1–5. **All scores are estimates, not measurements.**

| Add-on | Impact | Reach | Effort | Efficiency | Verdict |
| --- | --- | --- | --- | --- | --- |
| Calendar `.ics` reminders | 3 | 4 | 1 | 12.0 | Build |
| Call companion screen | 3 | 4 | 1 | 12.0 | Build (screen 5) |
| Printable case pack | 3 | 3 | 1 | 9.0 | Build |
| Family helper checklist | 3 | 3 | 1 | 9.0 | Build if time |
| Pre-payment scam check | 5 | 5 | 3 | 8.3 | **Skip:** crowded (Truecaller, Suspect Registry, startups); a false "safe" loses money |
| Bank grievance directory | 4 | 4 | 2 | 8.0 | Later; bank contacts not collected or verified |
| More Indian languages | 4 | 4 | 3 | 5.3 | Future work |
| Hindi voice intake | 5 | 4 | 4 | 5.0 | Future work |
| WhatsApp bot | 4 | 5 | 4 | 5.0 | Future work |
| Court/FIR helper for >₹50k | 4 | 2 | 4 | 2.0 | Later; a conditional reminder only |
| Shared scammer-handle list | 3 | 3 | 5 | 1.8 | **Don't build:** defamation and privacy |
| Bank reporting API | 4 | 2 | 5 | 1.6 | No buyer; no API |
| AI call recorder/transcriber | 3 | 2 | 5 | 1.2 | Deferred (6.5) |

**The research report's ranked add-ons** (effort in person-days, its own estimates):

| Rank | Add-on | Effort | Verdict |
| --- | --- | --- | --- |
| 1 | Rulebook corrections + demo clock | 0.5–1 day | Do now |
| 2 | Recovery-scam warning on tracker screens + a Checker rule | 0.5 day | Build |
| 3 | Compensation eligibility card ("likely eligible / unclear / not eligible", rule cited) + claim paragraph in bank letter | 1–2 days | Build |
| 4 | 120-day tracker: MRM checklist + Ombudsman date gating | 1–2 days | Build; cut to MRM checklist if M3 slips |
| 5 | Case-pack download + `.ics` export | 0.5 day | Build if time |

**Reconciled recommendation for the remaining build days (19–22 Dec).** The two lists agree on cheap, rule-plus-template work and on skipping prevention. The efficiency list misses the rulebook fix because it is a correction, not a feature; it must come first because every other output depends on it.

| Order | Work | Fits in | Day |
| --- | --- | --- | --- |
| 1 | Rulebook corrections + demo clock | Plan #5/#13/#16/#17 (GitHub #7/#15/#18/#19) | 19 Dec |
| 2 | Template call script from amount, UTR, time + call companion | Plan #12/#18 (GitHub #14/#20) | 19–21 Dec |
| 3 | "We never ask OTP/PIN" banner, recovery-scam card, Checker rule | Plan #18/#21 (GitHub #20/#23) | 21–22 Dec |
| 4 | Case-pack download + `.ics` reminders (+ family checklist inside the pack) | Plan #16/#18 (GitHub #18/#20) | 21 Dec |
| 5 | MRM checklist + Ombudsman gating, replacing the generic escalation draft | Plan #19 (GitHub #21) | 21 Dec; cut first |
| 6 | Compensation eligibility card | Stretch on 22 Dec, else future work | 22 Dec |

Do not let items 5–6 push out the M4 safety tests. The design already says to cut plan #19 before safety work.

---

## 10. Risks and open questions

### 10.1 Unverified facts

| Fact | Status |
| --- | --- |
| NPCI 2025–26 circulars, UPI limits, in-app fraud flows | Not verified from primary sources; keep out of the rulebook |
| Whether a victim who knowingly paid a fake seller is covered by RBI compensation | The RBI text neither includes nor excludes them; app must say "unclear" |
| Ombudsman no-reply escalation: day 30 or day 45 under the 2027 regime | Inference from "whichever is later"; verify against scheme text |
| Whether drafting dispute letters is legal advice (Advocates Act) | Not researched; keep "not legal advice" wording conservative |
| Call-recording law for recording a police officer | Untested legal question (DESIGN); not researched |
| SOP date of 2 Jan 2026 | Confirmed by press and LiveLaw, not from the PDF text itself |
| MRM timelines | None published |

### 10.2 Grilling decisions still open

1. **Scam-type list.** Which fixed set does Triage choose from?
2. **What is in Hindi.** UI only, or also the call script and letters? (Borrowed pattern: explain in Hindi, send letters in English.)
3. **A draft fails the Checker twice.** Show "needs checking", fall back to the template, or block?
4. **Call script: template or AI?** Limitation 1 argues for a template that needs only amount, UTR and time.
5. **Returning to a case.** With no accounts, how does the victim find it again? Case ID, download, or both?
6. **What "coerced" means.** RBI covers payments made "under coercion or duress"; the app needs a plain-language test.
7. **Account numbers.** Masked to the last 4 digits on screen; what is stored in the case file?
8. **Regime date.** Transaction date (research recommends) or report date?
9. **Public link and API key.** If the demo is public, who pays for calls, and how is the key protected?
10. **Field accuracy target.** Set after the first test run; who decides the bar?

---

## 11. Recommendations

1. **Fix the rulebook today.** FIR line not court order; both-channel 5-day rule; once per lifetime; one-year scheme; regime by transaction date; working days before 2027.
2. **Add a demo clock** so January 2027 scenarios pass pre-checks and show the new regime.
3. **Make the 1930 script reachable from screen 1** with only amount, UTR and time.
4. **Build the call companion** as designed: large text, tick boxes, acknowledgement check, officer's instructions box, no recording.
5. **Show "We never ask for OTP, PIN or fees" on every screen**, plus a recovery-scam warning and a matching Checker rule. At the MRM step, say to enter the portal OTP only on mrm-ncrp.mha.gov.in.
6. **Offer a case-pack download and `.ics` reminders**, with a family helper checklist inside.
7. **Replace the generic escalation draft** with an MRM checklist and Ombudsman date gating, if M3 holds.
8. **Treat the compensation card as a stretch**, with an honest "unclear" result and no promises.
9. **Protect M4.** Never drop safety tests for features.
10. **Recast the future buyer as a sponsor** (IDCARE model) and mark it unvalidated.
11. **Link to Chakshu and the Suspect Registry**; never build a scammer database or a scam checker.
12. **Report honestly on day 8.** Measure "deadlines correct" and "unsafe answers: 0". Label recovery impact as unmeasured. Never claim the app gets money back.

---

## 12. Sources

**Project files**

- `docs/DESIGN.md`
- `reports/UPI fraud victim product ideas.md`
- `research_notes/UPI fraud victim product ideas/` (india_existing_products.md, international_products.md, india_regulation.md, adjacent_ideas.md)

**Primary texts**

- [MHA SOP for NCRP-CFCFRMS, Custody, Restoration and Grievance Redressal (Jan 2026), bank-hosted copy](https://www.zoroastrianbank.bank.in/download/SOP-NCRP.pdf)
- [RBI Commercial Banks RBC Third Amendment Directions 2026](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543)
- [RBI 2017 customer liability circular](https://rbi.org.in/Scripts/NotificationUser.aspx?Id=11040)
- [RBI Integrated Ombudsman Scheme 2026 FAQ](https://www.rbi.org.in/scripts/FS_FAQs.aspx?Id=153)
- [PIB, I4C/CFCFRMS figures, Jul 2026](https://pib.gov.in/PressReleasePage.aspx?PRID=2290377)
- [NPCI UPI dispute redressal](https://npci.org.in/what-we-do/upi/dispute-redressal-mechanism)
- [Google Pay help](https://support.google.com/pay/india/answer/9780926)
- [Sanchar Saathi / Chakshu](https://sancharsaathi.gov.in/sfc/)
- [PSR, one year of APP reimbursement](https://www.psr.org.uk/news-and-updates/latest-news/news/one-year-on-impact-of-app-reimbursement-on-victims/)
- [GOV.UK, Report Fraud](https://www.gov.uk/government/news/report-fraud-new-service-from-city-of-london-police)
- [Stop Scams UK, 159](https://www.stopscamsuk.org.uk/159)
- [FTC, IdentityTheft.gov](https://www.ftc.gov/node/298207)
- [FTC, refund and recovery scams](https://consumer.ftc.gov/articles/refund-and-recovery-scams?r=seo)
- [AARP Fraud Watch helpline](https://www.aarp.org/money/scams-fraud/helpline.html)
- [NASC Targeting Scams report 2025](https://www.scamwatch.gov.au/system/files/targeting-scams-report-2025.pdf)
- [IDCARE, individuals](https://idcare.org/individuals); [IDCARE, organisations](https://www.idcare.org/organisations)
- [Singapore Police, Annual Scam and Cybercrime Brief 2025](https://www.police.gov.sg/-/media/SPF/Advisories/Scams/Annual-Scam-and-Cybercrime-Brief-2025.pdf)
- [Sarvam speech-to-text](https://www.sarvam.ai/speech-to-text)

**News**

- [Free Press Journal, 2025 complaints](https://www.freepressjournal.in/mumbai/over-24-lakh-cyber-complaints-22495-crore-fraud-reported-in-2025)
- [Free Press Journal, Money Restoration Module](https://www.freepressjournal.in/mumbai/relief-for-cyber-scam-victims-mha-launches-online-money-restoration-module-to-recover-frozen-funds)
- [IANS, six-year losses](https://ianslive.in/indians-lose-over-rs-52976-crore-to-cyber-frauds-over-six-years-report--20260103154943)
- [DeshGujarat, Rajya Sabha reply](https://deshgujarat.com/2025/12/03/over-rs-7130-crore-saved-in-23-02-lakh-cyber-fraud-complaints-govt-to-rs-mp-nathwani)
- [News On AIR, ₹7,000 crore saved](https://www.newsonair.gov.in/over-rs-7000-crore-saved-through-citizen-financial-)
- [News On AIR, e-Zero FIR](https://newsonair.gov.in/government-introduces-e-zero-fir-system-for-cybercrime-cases-in-18-states-and-uts/)
- [News On AIR, Suspect Registry](https://www.newsonair.gov.in/suspect-registry-of-identifiers-of-cyber-criminals-launched-in-collaboration-with-banks-and-financial-institutions-centre)
- [GKToday, Odisha e-Zero FIR](https://www.gktoday.in/odisha-police-launches-e-zero-fir-process/)
- [ThePrint, MRM beneficiaries](https://theprint.in/india/nearly-one-lakh-cyber-fraud-victims-benefitted-from-money-restoration-mechanism-amit-shah/2962847/)
- [NewsBytes, Haryana MRM](https://www.newsbytesapp.com/news/india/haryana-returns-251cr-to-scam-victims-with-38-mrm-success/tldr)
- [Inc42, Supreme Court 48-hour order](https://inc42.com/buzz/sc-asks-banks-to-release-frozen-cyber-fraud-funds-in-48-hours/)
- [Business Standard, LocalCircles survey](https://www.business-standard.com/finance/news/upi-transaction-fraud-india-survey-one-in-five-users-hit-localcircles-125062601141_1.html)
- [The420, seniors' losses](https://the420.in/?p=103901)
- [The420, recovery scam](https://the420.in/retired-teacher-recovery-scam-1438-lakh)
- [the420.in, 1930 explainer](https://the420.in/cybercrime-helpline-1930-report-fraud-money-recovery-india/)
- [Moneylife, 1930 call volume](https://moneylife.in/article/housing-society-problems-and-solutions-occupancy-rights-leakage-disputes-and-agm-decisions/article/fraud-alert-india-is-losing-over-22000-crore-a-year-in-cyber-scams-and-the-worst-is-yet-to-come/80612.html)
- [Business Today, MyUPI](https://www.businesstoday.in/latest/economy/story/bhim-app-gets-myupi-ai-assistant-with-247-multilingual-upi-support-key-features-explained-557091-2026-09-22)
- [TechCrunch, Truecaller Scam Checker](https://techcrunch.com/2026/09/27/truecaller-takes-its-scam-intelligence-to-the-open-web-as-it-looks-beyond-caller-id/)
- [TechCrunch, WhatsApp chatbot terms](https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform)
- [Tribune, ScamMukt](https://www.tribuneindia.com/news/business/scammukt-launches-indias-dedicated-ai-scam-protection-app-because-spotting-a-scam-is-now-a-basic-survival-skill-for-every-indian/)
- [inkl, Cyber Alert](https://www.inkl.com/news/driven-by-own-loss-student-from-telangana-develops-app-to-help-fraud-victims)

**Blogs, NGO analysis, self-claims**

- [CyberPeace, 1930 revamp](https://cyberpeace.org/resources/blogs/from-a-helpline-to-a-policy-instrument-what-the-1930-revamp-really-signals)
- [Bratby Law, APP reimbursement evaluation](https://bratby.law/app-fraud-reimbursement-evaluation/)
- [RTI Wiki, fake recovery agents](https://righttoinformation.wiki/fake-fund-recovery-agent-scam-india); [RTI Wiki, UPI fraud complaint](https://righttoinformation.wiki/cyber/upi-fraud-complaint)
- [Product Hunt, RealCheck](https://www.producthunt.com/products/realcheck/makers)
- [CyberBridge AI](https://musaletejas.github.io/cyberbridge-ai)
