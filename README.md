# Golden Hour Assistant

Helps someone who has just lost money to an online payment scam: they talk to an AI assistant (voice or text, English or Hindi), confirm a structured incident summary, and get guidance on what to do now, the details for 1930 and cybercrime.gov.in, a bank dispute letter, a deadline tracker and a case summary. It never files, calls or contacts a bank for anyone, and never asks for an OTP or PIN. How the agents work together: [ADR 015](docs/adr/015-ai-first-step-1-and-agent-coordination.md). [ADR 016](docs/adr/016-natural-step-1-conversation.md) makes the conversation more natural: urgent advice first, amounts in words, answers to questions, empathy, natural speech and interrupting by voice.

Booth website: [`site/`](site/README.md) · Design: [docs/DESIGN.md](docs/DESIGN.md) · Rules for contributors and Claude Code: [CLAUDE.md](CLAUDE.md)

Progress by milestone: [docs/MILESTONES.md](docs/MILESTONES.md).

## Quick start (Mac, Linux or Windows)

Needs Python 3.9 or newer (the one that comes with macOS works). No API key is needed for the demo.

```bash
git clone https://github.com/NisuTanmay1234/ISP-project.git
cd ISP-project
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install pydantic pytest
python3 server.py
```

Then open **http://localhost:8000**: one website with the project showcase and, under **Get help**, the working assistant (the app on its own is at http://localhost:8000/app/). Stop it with Ctrl+C. Use `python3 server.py --port 8080` if 8000 is taken.

### Voice assistant: free and local (recommended)

PaisaBodyguard can run **entirely on your Mac** with free, open-source models (Hugging Face
[speech-to-speech](https://github.com/huggingface/speech-to-speech), Whisper, Qwen3 and Kokoro). No
account, no API key, no cost, and the voice never leaves the laptop. It guides people through the
steps and explains scams, but it can't fill anything in or skip a step.

One-time setup on an Apple Silicon Mac (installs into its own `.voice-venv` folder):

```bash
scripts/local_voice/setup_mac.sh
scripts/local_voice/use_local.sh
```

Then, each time, use two Terminal windows in the `ISP-project` folder:

```bash
scripts/local_voice/run.sh      # window 1: the voice engine (wait for "Uvicorn running")
python3 server.py               # window 2: the app and booth website
```

The first start of `run.sh` downloads about 2–4 GB of models. Details: [ADR 013](docs/adr/013-local-voice-huggingface-speech-to-speech.md).

`run.sh` also starts the free local AI that writes and checks the NCRP description and bank letter
(Triage, Drafter and a separate Checker, on `127.0.0.1:8766`). Without it the app uses fixed templates.
Details: [ADR 014](docs/adr/014-local-ai-agents.md).

### Voice assistant (free, AnveVoice)

A talking assistant, **PaisaBodyguard**, can answer questions out loud in English or Hindi on the app
and the booth website. It runs on **AnveVoice's free plan**, which you set up once in its dashboard.
It explains scams, precautions and what to do after a scam, and guides people through the steps. It
**can't** fill anything in or skip a step: the app ignores any click or typing that doesn't come from
a real person, and the server checks every step again.

Setup (about 10 minutes): [docs/anvevoice/SETUP.md](docs/anvevoice/SETUP.md). You end up with one line in `.env`:

```bash
ANVEVOICE_EMBED_ID=your-embed-id-from-the-dashboard
```

Without it, the app and site work as before with no voice assistant. The older OpenAI Realtime version
is still available with `VOICE_PROVIDER=openai` and `OPENAI_API_KEY` (needs a paid OpenAI account):
see [ADR 011](docs/adr/011-voice-assistant-openai-realtime.md) and [ADR 012](docs/adr/012-anvevoice-widget.md).

Tests without accounts: `node tests/e2e/anvevoice_e2e.js` (server started with an example
`ANVEVOICE_EMBED_ID`) and `node tests/e2e/voice_e2e.js` (server started with `VOICE_PROVIDER=openai`).

### Hindi

Tap **A/अ** in the top bar: every screen, sheet and message switches to Hindi. The text lives in
`scripts/i18n/hi_source.py` (build with `python3 scripts/i18n/build.py`). It was drafted by the team's AI
assistant and still needs a fluent Hindi speaker to check it, line by line, in
[docs/review/hindi-review.md](docs/review/hindi-review.md). The booth website has the same switch (**हिंदी** in its top bar; text in `scripts/i18n/site_hi_source.py`, review sheet [docs/review/hindi-review-site.md](docs/review/hindi-review-site.md)); in Hindi, its “Open the app” links open the app in Hindi too. `node scripts/i18n/walk.js hi` and `node scripts/i18n/walk_site.js hi` list anything still in English.

### Booth timed test

Open **http://localhost:8000/app/?study=1** to time a volunteer on a made-up case (consent first; only step
times, Back/Help taps and a 1–7 ease score are kept, in the git-ignored `study/results.csv`).
`python3 scripts/study_report.py` writes the summary. How to run it: [docs/testing/usability-test.md](docs/testing/usability-test.md).

### The seven steps

The web app (`web/`, served by `server.py`) follows the v2 wireframes in `docs/wireframes/`:

| Step | Screen | You can't continue until… |
|---|---|---|
| 1 | Talk to our assistant (typed or spoken, English or Hindi), then the incident summary | you review the summary, fix anything marked in red and press “Confirm details” (calling 1930 is never required) |
| 2 | What happened? (already filled in, plus what to do now) | the scam type, when the money left and whether you were forced to pay are set |
| 3 | Add your proof (plus documents to keep ready and optional supporting files) | you upload a screenshot, paste the bank SMS, try an example, or tap “Type instead” |
| 4 | Is this right? | every yellow or red field is confirmed or fixed and passes the checks (12-digit UTR, date not after today) |
| 5 | Report it (1930 or cybercrime.gov.in, with what to say) | nothing required; an acknowledgement number, if typed, must be valid |
| 6 | Your documents | you open both documents and tick “I have read both and they are correct” |
| 7 | Your case | the case is saved with its ID, deadlines, letters and a downloadable summary |

The browser keeps the Continue button disabled until a step is complete, and the server checks every
step again (`agents/shared/validation.py`), so no step can be skipped. You can go back to any step you have
reached; if you change an answer, the later steps must be confirmed again. The headset **Help** button
on every screen lists 1930, cybercrime.gov.in, 112 and the RBI complaint portal. The app never calls
anyone, files anything or asks for an OTP, PIN or fee.

Demo clock: “today” is 6 Jan 2027, so the sample cases fall under the 2027 rules. Run
`GHA_REAL_CLOCK=1 python3 server.py` to use the real time in India.

## Full setup (for building the AI agents)

Needs Python 3.11 or 3.12 and an Anthropic API key.

```bash
git clone https://github.com/NisuTanmay1234/ISP-project.git
cd ISP-project
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then put your key after ANTHROPIC_API_KEY=
```

Never commit `.env`. If a key leaks, delete it in the Anthropic Console at once.

## Run

```bash
python3 server.py      # the website at http://localhost:8000 (the app alone at /app/)
streamlit run app.py   # the simple Streamlit version (no voice) at http://localhost:8501
pytest
```

## Demo mode

The app runs with no API key: try the sample cases, paste a bank SMS, or type the details.
When the local AI is not running, `agents/shared/demo.py` stands in for the agents (an SMS and
screenshot reader, simple triage rules and fixed draft templates), and `agents/drafting/prechecks.py` checks every draft
for the confirmed amount and UTR and for unsafe wording. Deadlines come from
`rules/rulebook.json`, checked against the RBI and MHA documents on 19 Dec 2026.

## Public link on Streamlit Community Cloud

`app.py` is a simple Streamlit version of the same flow (no voice): sample cases, the SMS reader, triage,
the 1930 call script, the checked NCRP fields and bank letter, deadlines, the restoration claim and
escalation letter, and the case summary. It calls the same code as `server.py`, so both give the same
results. The full app with the voice assistant needs `python3 server.py` on your own computer.

Run it on your computer first:

```bash
pip install -r requirements.txt
streamlit run app.py          # opens http://localhost:8501
```

Then make a public link (free, about 5 minutes):

1. Go to **share.streamlit.io** and click **Continue with GitHub**. Use a GitHub account that can see
   `NisuTanmay1234/ISP-project`, and allow Streamlit to read your repositories when GitHub asks.
2. Click **Create app** (top right), then **Deploy a public app from GitHub**.
3. Fill in: **Repository** `NisuTanmay1234/ISP-project`, **Branch** `main`, **Main file path** `app.py`.
   Optionally pick a name under **App URL** (for example `golden-hour-assistant`).
4. Click **Advanced settings**, choose **Python 3.12**, leave **Secrets** empty (demo mode needs no key),
   and click **Save**.
5. Click **Deploy**. The first start takes 2–3 minutes while it installs `requirements.txt`; then the app
   opens at your `….streamlit.app` link. Share that link.
6. Every push to `main` updates the app. If it ever shows an error, open **Manage app** (bottom right) to
   see the log, and click **⋮ → Reboot app** to restart it.

Good to know:
- Saved cases live on the app's temporary disk and disappear when Streamlit restarts the app (the app says so on
  the case screen). Use **Download summary** to keep a copy.
- "Today" is the demo date 6 Jan 2027, like `server.py`, so the sample cases fall under the 2027 rules.
- Only synthetic data. Never put a real `.env`, key or bank detail in the repository; any future key goes under
  **Secrets** in the app's settings (the local `.streamlit/secrets.toml` is git-ignored).
- Free apps go to sleep after a few days without visitors; the first visitor then clicks **Yes, get this app back
  up!** and waits a minute.

## Repository map

```
ISP-project/
├── server.py              # runs everything: the website, the app and the JSON API (python3 server.py)
├── app.py                 # simple Streamlit version (no voice), same code as server.py; for Streamlit Cloud
├── .streamlit/config.toml # theme for app.py
├── requirements.txt · pytest.ini · .env.example (copy to .env; never commit .env)
├── README.md · CLAUDE.md · PRIVACY.md
│
├── site/                  # the website (home page with the live assistant, How it works, Try it, Evidence, Team)
│   ├── index.html · login.html
│   ├── css/ · js/ · assets/ · vendor/ · src/   (src/scene.js builds js/scene.bundle.js)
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
│   ├── research/          # product report, product ideas, research notes
│   ├── review/            # Hindi review sheets, rulebook source check
│   ├── testing/           # booth timed test: how to run it, results
│   ├── anvevoice/ · wireframes/
│
├── cases/                 # saved cases and uploads (git-ignored)
└── study/                 # timed-test results (git-ignored)
```

## Contributing

Pick an open issue, write your name on it, work on a branch named `issue-N`, and open a pull request that says `Closes #N`. Another member reviews before merging.
