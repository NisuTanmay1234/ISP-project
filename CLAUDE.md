# CLAUDE.md

Golden Hour Assistant helps a UPI fraud victim act correctly in the first hour after a scam and then follow the case through to getting money restored. The victim uploads a payment screenshot or pastes a bank SMS; five components (Extractor, Triage, Drafter, Checker, Case Tracker) turn it into a checked 1930 call script, NCRP complaint fields, a bank dispute letter and a deadline tracker. It is an 8-day student demo (16–23 Dec 2026) on synthetic cases, not a live service. Full plan: `docs/DESIGN.md`.

## Stack

Python 3.11, Streamlit, anthropic, pydantic, pytest. Storage is JSON files in `cases/`.

## Folder layout

```
ISP-project/
├── CLAUDE.md              # this file
├── README.md              # what it is, how to run it
├── requirements.txt
├── .env.example           # ANTHROPIC_API_KEY= (real .env is git-ignored)
├── server.py              # local web server + JSON API for the seven-step flow (stdlib + pydantic)
├── web/                   # the web app: index.html, styles.css, app.js (follows docs/wireframes)
├── app.py                 # earlier Streamlit prototype of the case flow
├── agents/
│   ├── models.py          # Pydantic contracts shared by all agents
│   ├── extractor.py
│   ├── triage.py
│   ├── drafter.py
│   ├── checker.py
│   ├── tracker.py         # no AI for dates
│   ├── validation.py      # step gates, checked in the browser and again on the server
│   ├── demo.py            # code stand-ins for the AI agents until they are built
│   ├── voice.py           # voice assistant: local HF speech-to-speech (ADR 013), AnveVoice (012) or OpenAI (011)
│   └── intake.py          # voice intake bot: fixed questions, answer parsing, Sarvam AI client (ADR 014)
├── prompts/               # one .md system prompt per AI agent; intake_questions.json for the intake bot
├── rules/rulebook.json    # dated rules with sources
├── scenarios/             # generate.py + synthetic cases: images, SMS, expected.json
├── cases/                 # saved case files (git-ignored)
├── tests/                 # pytest; saved AI replies in tests/recordings/
└── docs/
    ├── DESIGN.md          # the build plan
    └── adr/               # new decisions: 011-short-title.md onward
```

## Rules

- Never commit `.env` or any API key.
- Only synthetic data, never real screenshots or bank details.
- Agents talk only through the models in `agents/models.py`.
- The Checker is always a separate API call from the Drafter.
- `tracker.py` uses no AI for dates.
- Rules come from `rules/rulebook.json`, never from memory.
- The app never files, calls, freezes money, asks for OTP/PIN/fees, or promises recovery.
- No step can be skipped: every gate in `agents/validation.py` is enforced by the server, not only the UI.
- The voice assistant (PaisaBodyguard) guides only: it may read, explain, go back, highlight or open Help, never fill, tick or continue. `app.js` ignores clicks and input that are not `isTrusted`, so no widget or script can pass a gate. Keys stay in `.env`; only the public AnveVoice embed id reaches the page. The Sarvam voice intake bot may fill steps 2–3 only with proposed values, which the victim confirms on step 4 with real clicks (ADR 014); Sarvam is called only from `server.py`.

## Working here

- One issue per branch (`issue-N`), one pull request per issue; run `pytest` before opening it.
- GitHub issue numbers are the plan numbers in `docs/DESIGN.md` plus 2 (plan #5 is issue #7).
