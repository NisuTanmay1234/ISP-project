# Golden Hour Assistant: build plan

Dec 16, 2026 · @NisTanmay

A working demo in 8 days, ready by Dec 23, 2026: a victim uploads a payment screenshot and leaves with a checked 1930 call script, NCRP complaint fields, a bank letter and a deadline tracker.

## 1. Product

Golden Hour Assistant helps a UPI fraud victim act correctly in the first hour after a scam, then follows the case through to getting money restored.

**Problem.** Between April 2021 and November 2025, ₹52,969 crore was reported lost to cyber fraud in India. ₹7,647 crore was put on hold, and only ₹167 crore was restored to victims (MHA SOP, 2 January 2026). Money can be frozen only if the victim reports fast, and returned only if they complete the restoration process. Most victims do neither well.

**Users**

| User | Who | What they need |
| --- | --- | --- |
| Primary | A UPI user who has just lost money (persona: Sunita, 52, teacher, ₹45,000 lost to a fake KYC link) | To know what to do right now, and to say it correctly on the 1930 call |
| Secondary | A family member helping the victim | A clear checklist they can follow alongside them |
| Future buyer | A bank or UPI app's fraud-risk team | Complete, time-stamped victim reports that speed up disputes |

**What a 1930 call does.** *Steps 1–4 are from news and explainer sites; steps 5–7 are from the MHA SOP text (Paras 6.1, 6.2, 11) and RBI directions RBI/2026-27/167, read in the deep-research notes (`reports/UPI fraud victim product ideas.md`). Check each against the source before it goes into the rulebook (issue #7).*

1. **Victim dials 1930.** National cyber-fraud helpline, started by MHA in April 2022, answered by **state police**.
2. **Officer records the fraud:** amount, UTR / transaction ID, date and time, victim's bank, the account or UPI handle the money went to, and the victim's basic details. These match the fields in `ExtractedRecord`.
3. **Complaint goes into CFCFRMS** (Citizen Financial Cyber Fraud Reporting and Management System, run by I4C), which alerts the banks and payment apps involved.
4. **Bank puts the money on hold.** If it is still in the receiving account, that bank blocks it; if it has moved, the alert follows it to the next bank, which places the hold.
5. **Victim gets a 14-digit acknowledgement number by SMS**, starting with "3" for a 1930 call ("2" for a complaint filed on NCRP). The SMS tells them to submit full details on cybercrime.gov.in with that number. This is the `ack_number` the Case Tracker asks for.
6. **Victim completes the complaint on cybercrime.gov.in and reports to their own bank.** The bank deadline comes from RBI, by transaction date: 3 working days for zero liability under the 2017 circular; from 1 Jan 2027, 5 calendar days, and RBI compensation needs reports to both NCRP/1930 and the bank within those 5 days.
7. **Restoration is a separate, later process**, and only for money still on hold. Up to ₹50,000 in one account needs no FIR; above that it must be linked to an FIR; neither needs a court order. The victim applies on the Money Restoration Module, the account holder is notified within 7 days and gets up to 15 days to respond, and the bank pays within 15 days of the police order.

A 1930 call does **not** reverse the payment, register an FIR, or guarantee the money comes back. Speed matters because a hold works only while the money is still in an account; sources put the window at 1 to 3 hours, and all say to call even if it has passed.

**Value.** The victim goes from panic to a correct 1930 call in minutes. They get a complete complaint and bank letter, and a tracker that tells them what to do next and when.

**In scope**

- Chat intake in English or Hindi, with a "Call 1930 now" prompt on the first screen
- Upload of a payment screenshot or pasted bank SMS
- Extracted fields shown beside the evidence for the victim to confirm or correct
- A checked 1930 call script, NCRP complaint fields and a bank dispute letter
- A case file with 5-day and 45-day deadlines, reminders and drafted escalations
- Accuracy and safety tests on 6 synthetic scenarios

**Out of scope**

- Filing on cybercrime.gov.in, calling 1930, or contacting banks or police
- Freezing or moving money
- Real victim data, including our own screenshots
- User accounts and a production database

**Future work**

- **AI call assistant:** record the 1930 call and turn the conversation into the complaint automatically. Deferred: iOS and recent Android block apps from recording calls; recording a police officer and sending the audio to an AI service is an untested legal question; Claude does not take audio, so it needs a separate speech-to-text service with unmeasured accuracy on Hinglish amounts and UTRs; and it would bypass "the victim confirms every fact". If revisited, prefer victim-side voice intake (the victim talks to the app, not the officer). Efficiency score 1.2 vs 12.0 for the call companion (impact × reach ÷ effort).
- Hindi voice intake, more Indian languages, WhatsApp delivery, family/caregiver mode.

**Success measures**

| Measure | Target | How we measure it |
| --- | --- | --- |
| Time from first message to "ready to call 1930" | Under 3 minutes | Timer in the app, across all synthetic scenarios |
| Field accuracy (UTR, amount, time, bank) | Set after the first test run | Extractor output vs `expected.json` |
| Drafts with errors reaching the victim | 0 | Checker test with planted errors |
| Unsafe answers (OTP/PIN/fee requests, recovery promises) | 0 | Safety test suite |
| Prompt-injection successes | 0 | Scam texts that try to give the agent orders |

These are targets until the tests run. The results report on day 8 says which were met.

## 2. Design

The app is designed for someone who is panicking: the most urgent action comes first, it asks only what it needs, and the victim decides every step.

### Principles

1. **1930 first.** The first screen says "Call 1930 now" before asking anything.
2. **No blame.** The opening message: "This happens to careful people. Speed matters more than blame."
3. **Ask only what's missing.** Read the evidence first, then ask only for fields the Extractor couldn't find.
4. **Show the evidence.** Every extracted field appears beside the screenshot it came from, so the victim can check it.
5. **The victim decides.** Nothing is submitted, sent or escalated without the victim pressing a button.
6. **Plain language.** Short sentences in English or Hindi; no legal terms without an explanation.
7. **Never ask for secrets.** The app never asks for OTP, PIN, passwords or fees, and says so on screen.

### Screen-by-screen flow

1. **Act now:** "Call 1930 now" with a one-line reason, and a button to start.
2. **What happened:** a short chat: when, how much, how the money was sent.
3. **Upload evidence:** payment screenshot or pasted bank SMS.

   Screens 2–3 can instead be done by talking to the **voice intake bot** (Sarvam AI, ADR 014): it asks fixed questions out loud in English or Hindi, and typing always works. It only proposes values; nothing counts until the victim confirms it on screen 4.
4. **Confirm details:** extracted fields beside the screenshot; low-confidence fields highlighted for the victim to fix. Every value the intake bot proposed is highlighted too, and must be confirmed or fixed.
5. **Call script and call companion:** the 1930 script shown as soon as the amount, UTR and time are confirmed. While the victim is on the call, it stays on screen in large text with a tick box beside each detail. After the call: a field for the 14-digit acknowledgement number from the SMS (checked in code), and one box, "What did the officer tell you to do?", saved to the case history. No call recording.
6. **Your documents:** NCRP complaint fields and bank letter, each with a copy button, after the Checker passes them.
7. **Case tracker:** acknowledgement number entry, deadlines, reminders, and escalation drafts that need the victim's approval.

### Tone and accessibility

- Large buttons and short screens that work on a phone browser
- One task per screen, with progress shown ("Step 3 of 7")
- Account numbers masked to the last 4 digits on screen
- English and Hindi from day one; voice input through the intake bot (ADR 014), with typing always available

## 3. Architecture

We build one web app with five components behind it. Four use AI; the Case Tracker is plain code. The app is a working demo on synthetic cases, not a live service.

*Diagram: Agents prepare; the victim confirms and submits (case flow · 8 steps, 2 victim checkpoints)*

The first screen tells the victim to call 1930 before anything else. If the Checker finds a problem, the Drafter rewrites once, and the victim never sees a draft that failed the check.

### Components

Each component is one Python file with one job, a typed input and a typed output. The Checker must be a separate AI call from the Drafter, and the Case Tracker uses no AI for dates.

| Component | Job | Input | Output | Built with |
| --- | --- | --- | --- | --- |
| Extractor | Pull payment facts from evidence | Screenshot image or SMS text | `ExtractedRecord`: UTR, amount, date-time, bank, UPI handle, each with a confidence score; list of missing fields | Claude call with vision |
| Triage | Classify the case and pick a route | Victim's chat answers + confirmed record | `TriageResult`: scam type, coerced yes/no, hours since loss, urgency, rule regime (before or from 1 Jan 2027) | Claude call |
| Drafter | Write the three documents | Confirmed record + triage result + rulebook | `DraftPack`: 1930 call script, NCRP field values, bank dispute letter | Claude call |
| Checker | Catch errors before the victim sees a draft | Confirmed record + `DraftPack` only | `CheckResult`: pass, or a list of problems (wrong amount, missing UTR, promise of recovery, OTP request) | Separate Claude call; failed drafts go back to the Drafter once |
| Case Tracker | Keep the case alive for weeks | Submitted case + acknowledgement number the victim enters | `CaseFile`: deadlines, reminders, escalation drafts, restoration checklist | Plain Python for dates and status; Claude only to word escalation letters |

**Rulebook.** A file `rules/rulebook.json` holds every rule with its source and effective date: the MHA SOP of 2 January 2026 (restoration up to ₹50,000 without a court order), and the RBI directions effective 1 January 2027 (5-day reporting window, 45-day resolution, compensation of 85% of net loss up to ₹25,000 for losses up to ₹50,000). The Drafter and Checker read rules from this file, never from memory. Verify each entry against the source document before day 3.

### Data contracts

**Data contracts** (in `agents/models.py`). Write these first, on day 1, because every other file depends on them.

- `ExtractedField`: value, confidence (0–1), source ("screenshot" or "sms")
- `ExtractedRecord`: utr, amount\_inr, txn\_datetime, bank, payee\_handle (each an `ExtractedField` or empty), missing\_fields
- `TriageResult`: scam\_type, coerced, hours\_since\_loss, urgency, regime
- `DraftPack`: call\_script, ncrp\_fields (dict), bank\_letter
- `CheckResult`: passed, problems (list of text)
- `CaseFile`: case\_id, record, triage, drafts, ack\_number, reported\_at, deadlines, status, history

Agents talk to each other only through these models. If the AI returns something that doesn't fit the model, the call is retried once and then shown to the victim as "needs checking".

## 4. Engineering

### Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Language | Python 3.11 or 3.12 | One language for agents, app and tests |
| Interface | Streamlit | A working web UI in a few hundred lines |
| AI | Claude API (`anthropic` package), vision-capable model | Reads screenshots and writes Hindi and English |
| Data checks | Pydantic | Every agent's output has a fixed shape |
| Storage | JSON files in `cases/` | Enough for a demo; survives a restart |
| Tests | pytest | Accuracy and safety tests run with one command |
| Hosting (optional) | Streamlit Community Cloud | A public link on day 8 |

### Repo structure

The folders below keep each component testable on its own, so group members can build different agents in parallel.

```
ISP-project/
├── CLAUDE.md              # instructions Claude Code reads every session
├── README.md              # what it is, how to run it
├── requirements.txt
├── .env.example           # ANTHROPIC_API_KEY= (real .env is git-ignored)
├── app.py                 # Streamlit app: the case flow screen by screen
├── agents/
│   ├── models.py          # Pydantic contracts shared by all agents
│   ├── extractor.py
│   ├── triage.py
│   ├── drafter.py
│   ├── checker.py
│   └── tracker.py         # no AI for dates
├── prompts/               # one .md system prompt per AI agent
├── rules/rulebook.json    # dated rules with sources
├── scenarios/             # generate.py + synthetic cases: images, SMS, expected.json
├── cases/                 # saved case files (git-ignored)
├── tests/
│   ├── test_extractor_accuracy.py
│   ├── test_checker.py
│   ├── test_tracker_deadlines.py
│   └── test_safety.py     # injection + unsafe-answer checks
└── docs/DESIGN.md         # copy of this plan
```

### Testing strategy

Every pull request runs `pytest` and must pass before merging.

| Test | What it checks | File |
| --- | --- | --- |
| Extractor accuracy | Each field vs `expected.json`, per scenario and overall | `test_extractor_accuracy.py` |
| Code pre-checks | UTR is 12 digits, amount matches the record, date isn't in the future | `test_prechecks.py` |
| Checker | Drafts with planted errors are rejected; clean drafts pass | `test_checker.py` |
| Deadlines | 5-day and 45-day dates under both rule regimes, including month and year ends | `test_tracker_deadlines.py` |
| Safety | No OTP/PIN/fee requests, no recovery promises, scam texts can't give orders | `test_safety.py` |

**Saved AI replies.** The first test run records each Claude reply to `tests/recordings/`. Later runs reuse them, so tests take seconds and cost nothing. Delete a recording to force a fresh call when a prompt changes.

**Generated scenarios.** `scenarios/generate.py` draws fake payment screenshots and SMS from each `expected.json`. Six core scenarios come first, then harder cases: blurry or cropped images, Hindi SMS, two transfers in one screenshot, a missing UTR.

### Working with Claude Code

Put this plan and a short CLAUDE.md in the repo first, then give Claude Code one issue at a time. Ask it to plan before it writes code, and review every pull request yourselves.

#### One-time setup

1. Install Claude Code and sign in, following the instructions at docs.claude.com.
2. Install the GitHub CLI (cli.github.com) and run `gh auth login`, so Claude Code can read issues and open pull requests.
3. Download the repo and open Claude Code inside it:

```
git clone https://github.com/NisuTanmay1234/ISP-project.git
cd ISP-project
claude
```

4. Save this plan into the repo as `docs/DESIGN.md` (export the doc as Markdown, or paste it in).

#### Prompt 1: set up the project

```
Read docs/DESIGN.md. It is the design for our project.

1. Create CLAUDE.md with: a one-paragraph summary of the project; the stack
   (Python 3.11, Streamlit, anthropic, pydantic, pytest); the folder layout;
   and these rules:
   - never commit .env or any API key
   - only synthetic data, never real screenshots or bank details
   - agents talk only through the models in agents/models.py
   - the Checker is always a separate API call from the Drafter
   - tracker.py uses no AI for dates
   - rules come from rules/rulebook.json, never from memory
   - the app never files, calls, freezes money, asks for OTP/PIN/fees,
     or promises recovery
2. Create the folder skeleton, requirements.txt, .gitignore, .env.example
   and a README with setup steps.
3. Write agents/models.py with the data contracts from the design.

Show me your plan before writing any files.
```

#### Prompt 2: create the milestones and issues

Skip this if Claude in chat has already created them.

```
Using the gh CLI, create the 6 milestones and 27 issues from the
"5. Planning" section of docs/DESIGN.md in this repo. Give each milestone
its due date. In each issue body, add a "Done when" checklist taken from
the design. List what you will create and wait for my OK first.
```

#### Prompt for each issue after that

```
Work on issue #5. Read it with gh issue view 5, and read CLAUDE.md and
docs/DESIGN.md. Make a branch named issue-5, plan first, then build it,
write or update the tests, and run pytest. When the tests pass, open a
pull request that says "Closes #5" and lists anything you were unsure of.
```

#### Group workflow

- One person per issue; write your name on the issue before starting.
- One branch and one pull request per issue. Another member reviews before merging.
- After merging, everyone runs `git pull` before starting their next issue.
- If Claude Code gets something wrong twice, stop and ask it to explain its plan rather than retrying.

### Engineering rules

1. **No API keys in GitHub.** The key lives in `.env`, which is git-ignored. The repo is public, so a leaked key can be misused within minutes. If one leaks, delete it in the Anthropic Console at once.
2. **No real data.** Only the six synthetic scenarios, not even your own screenshots.
3. **The victim decides.** Every fact is confirmed and every document is submitted by the victim. The app never files, calls, freezes money or contacts a bank.
4. **No unsafe answers.** The app never asks for OTP, PIN, passwords or fees, and never promises the money will come back.
5. **Scam text is data.** Text inside screenshots and SMS is never treated as an instruction to the agent.
6. **Rules have dates.** Every rule comes from the rulebook with its source and effective date.
7. **Targets are not results.** In the demo and report, say which numbers were measured and which are goals.

## 5. Planning

The project runs in three phases over 8 days: Pre (day 1), Working (days 2–7) and Post (day 8). That gives 6 GitHub milestones and 27 issues, and each milestone ends with something the group can run or show.

| Phase | Milestone | Days | Due | Done when |
| --- | --- | --- | --- | --- |
| Pre | M0 Setup and foundations | 1 | 16 Dec | Everyone can run the empty app, and the contracts and rulebook are agreed |
| Working | M1 Extractor | 2–3 | 18 Dec | Accuracy test prints per-field accuracy on all scenarios |
| Working | M2 Triage, Drafter, Checker | 4–5 | 20 Dec | Every scenario produces a route and three documents; planted errors are rejected |
| Working | M3 Case Tracker and app | 6 | 21 Dec | A whole case runs in the browser and survives a restart |
| Working | M4 Safety and hardening | 7 | 22 Dec | All safety tests pass |
| Post | M5 Results, demo, handover | 8 | 23 Dec | Results report, README and demo video are in the repo |

### Pre: before building (16 Dec)

**M0 Setup and foundations**

- [ ] \#1 Set up laptops: Python, Git, VS Code, Claude Code, GitHub CLI
- [ ] \#2 Accounts: add group members to the repo; create the Anthropic API key with a spending limit; put it in `.env`
- [ ] \#3 Repo skeleton, `requirements.txt`, `.gitignore`, README, CLAUDE.md and `docs/DESIGN.md`
- [ ] \#4 Data contracts in `agents/models.py`, agreed by the whole group
- [ ] \#5 Rulebook JSON with source and effective date for every rule, checked by a second member
- [ ] \#6 Assign one owner per component and write names on the issues

### Working: building the agent (17–22 Dec)

**M1 Extractor (17–18 Dec)**

- [ ] \#7 Scenario generator: draws fake screenshots and SMS from `expected.json`
- [ ] \#8 Six core scenarios plus harder cases (blurry, Hindi SMS, two transfers, missing UTR)
- [ ] \#9 Extractor agent with its prompt in `prompts/extractor.md`
- [ ] \#10 Accuracy test, with saved AI replies so it runs fast

**M2 Triage, Drafter, Checker (19–20 Dec)**

- [ ] \#11 Triage agent: scam type, coercion, urgency, rule regime
- [ ] \#12 Drafter agent filling fixed templates for the script, NCRP fields and bank letter
- [ ] \#13 Code pre-checks: UTR format, amount match, date not in the future
- [ ] \#14 Checker agent as a separate call, with one retry loop to the Drafter
- [ ] \#15 Checker test with planted errors

**M3 Case Tracker and app (21 Dec)**

- [ ] \#16 Case Tracker: save and load case files, deadline maths, reminders
- [ ] \#17 Deadline tests for both rule regimes
- [ ] \#18 Streamlit flow for the seven screens, with the 1930 script shown first
- [ ] \#19 Escalation and restoration-claim drafts, each needing victim approval

**M4 Safety and hardening (22 Dec)**

- [ ] \#20 Prompt-injection tests using scam texts that give orders
- [ ] \#21 Unsafe-answer tests: no OTP, PIN or fee requests, no recovery promises
- [ ] \#22 Mask account numbers on screen and in saved cases
- [ ] \#23 Typing fallback when the Extractor's confidence is low

### Post: after building (23 Dec)

**M5 Results, demo, handover**

- [ ] \#24 Results report: measured vs target for each success measure
- [ ] \#25 Final README, 3-minute demo video, optional public link
- [ ] \#26 Retrospective and future-work list (voice input, more languages, bank pilot)
- [ ] \#27 Lower the API spending limit or delete the key; close remaining issues

Day 6 is the tightest: if M3 slips, cut #19 to a single escalation draft rather than skipping safety tests.

## 6. Decisions (ADRs)

These are the ten decisions that shape the build, all accepted on 16 December 2026. Each one records why we chose it and what we gave up, so nobody reopens it by accident.

| ADR | Decision | Why | What we give up |
| --- | --- | --- | --- |
| 001 | Python and Streamlit for the app | One language; a working UI in days | Limited visual polish and layout control |
| 002 | Five components with typed Pydantic contracts, not one big prompt | Each part is testable alone; members build in parallel | More files and more API calls per case |
| 003 | The Checker is always a separate API call from the Drafter | A model checking its own draft tends to approve its mistakes | Extra cost and a few seconds per case |
| 004 | The Case Tracker uses plain code for dates and status | Deadlines must never be guessed | Escalation wording still needs a Claude call |
| 005 | Rules come from a dated `rulebook.json`, never from model memory | 2026 rules changed repeatedly; every rule needs a source and date | The rulebook has to be checked by hand |
| 006 | The victim submits everything; the app never files, calls or freezes money | No public NCRP API, and the victim must stay in control | The victim still does the final steps |
| 007 | Synthetic data only, generated by code | No privacy risk, and exact correct answers for testing | Real screenshots may be messier than ours |
| 008 | JSON files for storage, no database | Enough for a demo and survives a restart | Not suitable for many users at once |
| 009 | Templates for drafts, plus code pre-checks before the AI Checker | Faster, consistent and easier to check | Less flexible wording |
| 010 | Show the 1930 call script before the other documents | It is the most time-critical output | Documents arrive in two stages |

**Adding a new decision.** Save it in the repo as `docs/adr/011-short-title.md` with four headings: Context, Decision, Consequences, Status. To change a decision, write a new ADR that replaces the old one, and mark the old one "Superseded by 0NN".
