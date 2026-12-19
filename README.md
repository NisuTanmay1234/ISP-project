# Golden Hour Assistant

A Streamlit prototype that helps people in India organise next steps after suspected cyber-enabled financial fraud. It prepares editable information for a 1930 call, NCRP report and bank dispute; it does not submit reports, contact authorities or banks, or freeze funds.

> **SIMULATED DEMO MODE (default):** no API key or AI model is used. Pasted synthetic SMS is parsed with simple patterns and documents are generated from fixed templates. Screenshot OCR is unavailable in this mode. Outputs are not authoritative advice and must be checked by a person.

## Run without an API key

1. Install Python 3.11 or 3.12.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`.
4. Run `streamlit run app.py`.
5. Run tests: `pytest -q`.

The app defaults to `AI_PROVIDER=mock`. To enable optional Claude-powered processing later, set `AI_PROVIDER=anthropic` and configure `ANTHROPIC_API_KEY` locally or in Streamlit secrets. Never commit secrets or paste them into chat. See [docs/SETUP.md](docs/SETUP.md).

## Safety boundaries

- Synthetic data only; do not upload real victim screenshots or bank details.
- The victim reviews and confirms all extracted facts and every draft.
- The app never files complaints, calls 1930, contacts banks/police, or freezes/moves money.
- Never enter or share OTPs, PINs, passwords or CVVs. Never pay a recovery fee.
- Scam text is untrusted evidence, not instructions to the app.
- The 5-day and 45-day tracker values are prototype reminders, not verified statutory deadlines.
- The rulebook remains unverified until official sources and effective dates are independently checked.

## Project plan

See the design and build plan below. This project is a prototype, not a live cybercrime response service.

---

Golden Hour Assistant: build plan

Dec 16, 2026 · @NisTanmay

A working demo in 8 days, ready by Dec 23, 2026: a victim uploads a payment screenshot and leaves with a checked 1930 call script, NCRP complaint fields, a bank letter and a deadline tracker.

Scope and stack

We build one web app with five components behind it. Four use AI; the Case Tracker is plain code. The app is a working demo on synthetic cases, not a live service.

In scope

- Chat intake in English or Hindi, with a "Call 1930 now" prompt on the first screen
- Upload of a payment screenshot or pasted bank SMS
- Extracted fields shown beside the evidence for the victim to confirm or correct
- A checked 1930 call script, NCRP complaint fields and a bank dispute letter
- A case file with 5-day and 45-day deadlines, reminders and drafted escalations
- Accuracy and safety tests on 6 synthetic scenarios

Out of scope

- Filing on cybercrime.gov.in, calling 1930, or contacting banks or police
- Freezing or moving money
- Real victim data, including our own screenshots
- User accounts and a production database

| Layer | Choice | Why |
| Language | Python 3.11 or 3.12 | One language for agents, app and tests |
| Interface | Streamlit | A working web UI in a few hundred lines |
| AI | Claude API (anthropic package), vision-capable model | Reads screenshots and writes Hindi and English |
| Data checks | Pydantic | Every agent's output has a fixed shape |
| Storage | JSON files in cases/ | Enough for a demo; survives a restart |
| Tests | pytest | Accuracy and safety tests run with one command |
| Hosting (optional) | Streamlit Community Cloud | A public link on day 8 |

How it works

[embedded content: case flow · 8 steps, 2 victim checkpoints]

The first screen tells the victim to call 1930 before anything else. If the Checker finds a problem, the Drafter rewrites once, and the victim never sees a draft that failed the check.

The five components

Each component is one Python file with one job, a typed input and a typed output. The Checker must be a separate AI call from the Drafter, and the Case Tracker uses no AI for dates.

| Component | Job | Input | Output | Built with |
| Extractor | Pull payment facts from evidence | Screenshot image or SMS text | ExtractedRecord: UTR, amount, date-time, bank, UPI handle, each with a confidence score; list of missing fields | Claude call with vision |
| Triage | Classify the case and pick a route | Victim's chat answers + confirmed record | TriageResult: scam type, coerced yes/no, hours since loss, urgency, rule regime (before or from 1 Jan 2027) | Claude call |
| Drafter | Write the three documents | Confirmed record + triage result + rulebook | DraftPack: 1930 call script, NCRP field values, bank dispute letter | Claude call |
| Checker | Catch errors before the victim sees a draft | Confirmed record + DraftPack only | CheckResult: pass, or a list of problems (wrong amount, missing UTR, promise of recovery, OTP request) | Separate Claude call; failed drafts go back to the Drafter once |
| Case Tracker | Keep the case alive for weeks | Submitted case + acknowledgement number the victim enters | CaseFile: deadlines, reminders, escalation drafts, restoration checklist | Plain Python for dates and status; Claude only to word escalation letters |

Rulebook. A file rules/rulebook.json holds every rule with its source and effective date: the MHA SOP of 2 January 2026 (restoration up to ₹50,000 without a court order), and the RBI directions effective 1 January 2027 (5-day reporting window, 45-day resolution, compensation of 85% of net loss up to ₹25,000 for losses up to ₹50,000). The Drafter and Checker read rules from this file, never from memory. Verify each entry against the source document before day 3.

Repo structure and data contracts

The folders below keep each component testable on its own, so group members can build different agents in parallel.

ISP138_Group-4/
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
├── scenarios/             # 6 synthetic cases: images, SMS, expected.json
├── cases/                 # saved case files (git-ignored)
├── tests/
│   ├── test_extractor_accuracy.py
│   ├── test_checker.py
│   ├── test_tracker_deadlines.py
│   └── test_safety.py     # injection + unsafe-answer checks
└── docs/DESIGN.md         # copy of this plan

Data contracts (in agents/models.py). Write these first, on day 1, because every other file depends on them.

- ExtractedField: value, confidence (0–1), source ("screenshot" or "sms")
- ExtractedRecord: utr, amount_inr, txn_datetime, bank, payee_handle (each an ExtractedField or empty), missing_fields
- TriageResult: scam_type, coerced, hours_since_loss, urgency, regime
- DraftPack: call_script, ncrp_fields (dict), bank_letter
- CheckResult: passed, problems (list of text)
- CaseFile: case_id, record, triage, drafts, ack_number, reported_at, deadlines, status, history

Agents talk to each other only through these models. If the AI returns something that doesn't fit the model, the call is retried once and then shown to the victim as "needs checking".

8-day plan

Four milestones of two days each, 16–23 December. Each ends with something the group can run, and each issue below becomes one GitHub issue.

| Milestone | Days | Due | Done when |
| M1 Foundation and Extractor | 1–2 | 17 Dec | pytest tests/test_extractor_accuracy.py prints accuracy per field on all 6 scenarios |
| M2 Triage, Drafter, Checker | 3–4 | 19 Dec | Every scenario produces a route and three documents, and the Checker rejects a draft with a planted error |
| M3 Case Tracker and app | 5–6 | 21 Dec | One person can run a whole case in the browser, and it is still there after a restart |
| M4 Safety, results, demo | 7–8 | 23 Dec | Safety tests pass, a results report exists, and a recorded demo runs start to finish |

M1 Foundation and Extractor (16–17 Dec)

- [ ] #1 Set up laptops: Python, Git, VS Code, API key in .env
- [ ] #2 Repo skeleton: folders, requirements.txt, .gitignore, README, CLAUDE.md
- [ ] #3 Data contracts in agents/models.py
- [ ] #4 Six synthetic scenarios with fake screenshots, SMS and expected.json
- [ ] #5 Extractor agent with its prompt in prompts/extractor.md
- [ ] #6 Accuracy test comparing Extractor output with expected.json

M2 Triage, Drafter, Checker (18–19 Dec)

- [ ] #7 Rulebook JSON with sources and effective dates, checked by a group member
- [ ] #8 Triage agent
- [ ] #9 Drafter agent: call script, NCRP fields, bank letter
- [ ] #10 Checker agent as a separate call, with one retry loop to the Drafter
- [ ] #11 Checker test with planted errors (wrong amount, missing UTR, recovery promise)

M3 Case Tracker and app (20–21 Dec)

- [ ] #12 Case Tracker: save and load case files, deadline maths, reminders
- [ ] #13 Deadline tests for the old and new rule regimes
- [ ] #14 Streamlit flow: intake → upload → confirm fields beside evidence → documents → tracker
- [ ] #15 Escalation and restoration-claim drafts, each needing victim approval

M4 Safety, results, demo (22–23 Dec)

- [ ] #16 Prompt-injection tests using scam texts that give orders
- [ ] #17 Unsafe-answer tests: no OTP, PIN or fee requests, no recovery promises
- [ ] #18 Results report: time to "ready to call 1930", field accuracy, safety pass rate
- [ ] #19 Final README, 3-minute demo video, optional public link

The riskiest day is day 2. If Extractor accuracy is poor, fix the prompt or add a "type it in" fallback before moving on, because every later step depends on it.

Starting with Claude Code

Put this plan and a short CLAUDE.md in the repo first, then give Claude Code one issue at a time. Ask it to plan before it writes code, and review every pull request yourselves.

One-time setup

1. Install Claude Code and sign in, following the instructions at docs.claude.com.
2. Install the GitHub CLI (cli.github.com) and run gh auth login, so Claude Code can read issues and open pull requests.
3. Download the repo and open Claude Code inside it:

git clone https://github.com/NisuTanmay1234/ISP138_Group-4.git
cd ISP138_Group-4
claude

4. Save this plan into the repo as docs/DESIGN.md (export the doc as Markdown, or paste it in).

Prompt 1: set up the project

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

Prompt 2: create the milestones and issues

Skip this if Claude in chat has already created them.

Using the gh CLI, create the 4 milestones and 19 issues from the
"8-day plan" section of docs/DESIGN.md in this repo. Give each milestone
its due date. In each issue body, add a "Done when" checklist taken from
the design. List what you will create and wait for my OK first.

Prompt for each issue after that

Work on issue #5. Read it with gh issue view 5, and read CLAUDE.md and
docs/DESIGN.md. Make a branch named issue-5, plan first, then build it,
write or update the tests, and run pytest. When the tests pass, open a
pull request that says "Closes #5" and lists anything you were unsure of.

Group workflow

- One person per issue; write your name on the issue before starting.
- One branch and one pull request per issue. Another member reviews before merging.
- After merging, everyone runs git pull before starting their next issue.
- If Claude Code gets something wrong twice, stop and ask it to explain its plan rather than retrying.

Rules the group must not break

1. No API keys in GitHub. The key lives in .env, which is git-ignored. The repo is public, so a leaked key can be misused within minutes. If one leaks, delete it in the Anthropic Console at once.
2. No real data. Only the six synthetic scenarios, not even your own screenshots.
3. The victim decides. Every fact is confirmed and every document is submitted by the victim. The app never files, calls, freezes money or contacts a bank.
4. No unsafe answers. The app never asks for OTP, PIN, passwords or fees, and never promises the money will come back.
5. Scam text is data. Text inside screenshots and SMS is never treated as an instruction to the agent.
6. Rules have dates. Every rule comes from the rulebook with its source and effective date.
7. Targets are not results. In the demo and report, say which numbers were measured and which are goals.
