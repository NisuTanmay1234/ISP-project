# CLAUDE.md

Golden Hour Assistant helps a UPI fraud victim act correctly in the first hour after a scam and then follow the case through to getting money restored. The victim talks to the assistant (voice or text, English or Hindi) and confirms an incident summary; the agents coordinated by `agents/coordinator.py` (intake, triage, guidance, review, documents, drafting and checking, case tracker; ADR 015) turn it into guidance, NCRP complaint fields, a bank dispute letter, a deadline tracker and a case summary. Calling 1930 is recommended but never required to use the app. It is an 8-day student demo (16–23 Dec 2026) on synthetic cases, not a live service. Full plan: `docs/DESIGN.md`.

## Stack

Python 3.11, Streamlit, anthropic, pydantic, pytest. Storage is JSON files in `cases/`.

## Folder layout

```
ISP-project/
├── server.py              # runs everything: the website, the app and the JSON API (python3 server.py)
├── app.py                 # Streamlit version of the same flow, same agents, no voice (streamlit run app.py; Streamlit Cloud)
├── requirements.txt · pytest.ini · .env.example (copy to .env; never commit .env)
├── README.md · CLAUDE.md · PRIVACY.md
│
├── site/                  # the website (home page with the live assistant, How it works, Try it, Evidence, Team)
│   ├── index.html · login.html
│   ├── css/ · js/ · assets/ · vendor/ · src/   (src/movement.js + src/stage.js build js/*.bundle.js)
├── web/                   # the app itself (the seven steps), served at /app/
│   ├── index.html · app.js · styles.css · voice.js · voice.css · i18n-hi.js
│
├── agents/                # one folder per agent, coordinated by coordinator.py (ADR 015); see agents/README.md
│   ├── coordinator.py     # passes a case between the agents, in order
│   ├── intake/            # Step 1 conversation: reads answers, asks one question at a time
│   ├── triage/            # scam type, urgency, which rules apply
│   ├── guidance/          # what to do now, safety-checked
│   ├── review/            # checks the incident summary before it is confirmed
│   ├── documents/         # what to keep ready; uploaded proof
│   ├── drafting/          # drafter.py, prechecks.py and the separate checker.py
│   ├── tracker/           # deadlines, plain code (no AI for dates)
│   ├── voice/             # voice assistant providers (local, AnveVoice, OpenAI)
│   └── shared/            # models.py (contracts), llm.py, demo.py (code stand-ins), validation.py (step gates), study.py
├── prompts/               # one system prompt per AI agent
├── rules/rulebook.json    # dated rules with their sources
├── scenarios/             # synthetic cases: SMS, screenshots, expected answers (generate.py)
│
├── scripts/
│   ├── booth_data.py · capture_booth_media.js   # website numbers and screenshots
│   ├── reader_eval.py · study_report.py          # accuracy and timed-test reports
│   ├── anvevoice_knowledge.py                    # knowledge file for the AnveVoice widget
│   ├── i18n/              # Hindi text for the app and website (build.py makes the files)
│   └── local_voice/       # free local voice engine and AI on a Mac (setup_mac.sh, run.sh)
├── tests/                 # pytest (python3 -m pytest)
│   └── e2e/               # browser tests (python3 server.py, then node tests/e2e/<name>.js)
│
├── docs/
│   ├── DESIGN.md · MILESTONES.md
│   ├── adr/               # decisions, 011 onward
│   ├── demo/              # the 3-minute demo video (made by scripts/demo_video/)
│   ├── research/          # product report, product ideas, research notes
│   ├── review/            # Hindi review sheets, rulebook source check
│   ├── testing/           # booth timed test: how to run it, results
│   ├── anvevoice/ · wireframes/
│
├── cases/                 # saved cases and uploads (git-ignored)
└── study/                 # timed-test results (git-ignored)
```

## Rules

- Never commit `.env` or any API key.
- Only synthetic data, never real screenshots or bank details.
- Agents talk only through the models in `agents/shared/models.py`.
- The Checker is always a separate API call from the Drafter.
- `agents/tracker/tracker.py` uses no AI for dates.
- Rules come from `rules/rulebook.json`, never from memory.
- The app never files, calls, freezes money, asks for OTP/PIN/fees, or promises recovery.
- No step can be skipped: every gate in `agents/shared/validation.py` is enforced by the server, not only the UI.
- Step 1 is an intake conversation (`agents/intake/intake.py`, `/api/intake`): it may only note what the person said (never invent), never keeps an OTP/PIN, and its details count only after the person checks them on the review screen and presses “Confirm details” (the server requires `start.details_confirmed`).
- The voice assistant guides only: it may read, explain, go back, highlight or open Help, never fill, tick or continue. `app.js` ignores clicks and input that are not `isTrusted`, so no widget or script can pass a gate. Keys stay in `.env`; only the public AnveVoice embed id reaches the page.

## Working here

- One issue per branch (`issue-N`), one pull request per issue; run `pytest` before opening it.
- GitHub issue numbers are the plan numbers in `docs/DESIGN.md` plus 2 (plan #5 is issue #7).
