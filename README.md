# Golden Hour Assistant

Helps a UPI fraud victim act in the first hour after a scam: upload a payment screenshot or bank SMS and get a checked 1930 call script, NCRP complaint fields, a bank dispute letter and a deadline tracker. A student demo on synthetic data only; it never files, calls or contacts a bank for you.

Booth website: [`site/`](site/README.md) · Design: [docs/DESIGN.md](docs/DESIGN.md) · Rules for contributors and Claude Code: [CLAUDE.md](CLAUDE.md)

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

Then open **http://localhost:8000** for the app and **http://localhost:8000/booth/** for the booth website. Stop it with Ctrl+C. Use `python3 server.py --port 8080` if 8000 is taken.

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

### Voice intake bot (Sarvam)

Instead of filling in steps 2 and 3, the victim can tap **Talk instead** and answer a few fixed
questions out loud, in English or Hindi: how much, when, how it was sent, forced or not, what happened,
the UTR, the bank and where the money went. The bot speaks each question (Sarvam text-to-speech),
records the answer (at most 25 seconds), turns it into text (Sarvam speech-to-text) and reads the
amount, date, UTR and so on with plain code. It skips questions the bank SMS already answered. Typing
always works instead of speaking.

The bot only **proposes**: on step 4 every value it filled is a yellow row that the victim confirms or
fixes with a real tap, and the server refuses to go on until each one is confirmed. It never asks for an
OTP, PIN, password, fee or full account number. Details: [ADR 014](docs/adr/014-voice-intake-bot-sarvam.md).

Setup: sign up in the [Sarvam dashboard](https://indus.sarvam.ai) (₹100 of free credits for every verified user),
create an API key and add one line to `.env`, then restart `python3 server.py`:

```bash
SARVAM_API_KEY=your-key
```

Without a key the bot runs **text-only** (you type the answers) and everything else works. The key stays
on the server; recordings go to Sarvam's servers in India, so test only with made-up answers.
Test without an account: `node tests/e2e/intake_e2e.js` (with `python3 server.py` running).

### The seven steps

The web app (`web/`, served by `server.py`) follows the v2 wireframes in `docs/wireframes/`:

| Step | Screen | You can't continue until… |
|---|---|---|
| 1 | Call 1930 now | you tick “I have called 1930” |
| 2 | What happened? | you pick the scam type, when the money left and whether you were forced to pay (or answer the intake bot) |
| 3 | Add your proof | you upload a screenshot, paste the bank SMS, try a sample, tap “Type instead”, or answer the intake bot |
| 4 | Is this right? | every yellow or red field, and every answer the intake bot filled in, is confirmed or fixed and passes the checks (12-digit UTR, date not after today) |
| 5 | Read this on the call | you enter a valid 14-digit acknowledgement number (starts with 3 or 2) |
| 6 | Your documents | you open both documents and tick “I have read both and they are correct” |
| 7 | Your case | the case is saved with its ID, deadlines, next check and letters |

The browser keeps the Continue button disabled until a step is complete, and the server checks every
step again (`agents/validation.py`), so no step can be skipped. You can go back to any step you have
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
python3 server.py      # the seven-step web app, http://localhost:8000
streamlit run app.py   # the earlier Streamlit prototype
pytest
```

## Demo mode

The app runs with no API key: try the sample cases, paste a bank SMS, or type the details.
Until the AI agents are built, `agents/demo.py` stands in for them (a regex SMS reader,
simple triage rules and fixed draft templates), and `agents/prechecks.py` checks every draft
for the confirmed amount and UTR and for unsafe wording. Deadlines come from
`rules/rulebook.json`, which is still an unverified draft (issue #7).

## Public link on Streamlit Community Cloud

1. Sign in at share.streamlit.io with the GitHub account that can see this repo.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Repository `NisuTanmay1234/ISP-project`, branch `main` (or the branch you want to show), main file `app.py`.
4. Under **Advanced settings**, pick Python 3.12. No secrets are needed for demo mode.
   When the AI agents are added, put `ANTHROPIC_API_KEY = "..."` under **Secrets**, never in the repo.
5. Click **Deploy**. Every push to that branch updates the link.

Saved cases live on the app's disk and can be wiped when the app restarts.

## Contributing

Pick an open issue, write your name on it, work on a branch named `issue-N`, and open a pull request that says `Closes #N`. Another member reviews before merging.
