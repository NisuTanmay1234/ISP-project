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

### Voice assistant (PaisaBodyguard)

A voice assistant you can talk to in English or Hindi sits at the bottom of every step. It explains
terms, says what each screen needs, and highlights the right button. It **never** fills anything in,
skips a step or asks for an OTP, PIN or bank numbers. It uses the OpenAI Realtime API, so it needs an
OpenAI API key. The steps work fine without one.

```bash
cp .env.example .env      # once
open -e .env              # Mac: put your key after OPENAI_API_KEY=, save
python3 server.py         # the start-up lines should say "Voice  on (gpt-realtime-2.1)"
```

PaisaBodyguard is also on the **booth website** (http://localhost:8000/booth/), as a floating card in the corner.
There it acts as a tour guide: it explains the project, reads the measured results and limits from
the page, and opens tabs to show things. It only appears when the site is served by `server.py` and
the key is set; on a static host like GitHub Pages it is left out, because there is no server to
keep the key safe.

Open http://localhost:8000, tap **Talk** at the bottom, read the notice, then tap **Start with
microphone** and allow the microphone. The key stays on the server; the browser only gets a
10-minute session key. Design: [docs/adr/011](docs/adr/011-voice-assistant-openai-realtime.md).
Test without a key or microphone: `node tests/e2e/voice_e2e.js` (needs Node and Playwright).

### The seven steps

The web app (`web/`, served by `server.py`) follows the v2 wireframes in `docs/wireframes/`:

| Step | Screen | You can't continue until… |
|---|---|---|
| 1 | Call 1930 now | you tick “I have called 1930” |
| 2 | What happened? | you pick the scam type, when the money left and whether you were forced to pay |
| 3 | Add your proof | you upload a screenshot, paste the bank SMS, try a sample, or tap “Type instead” |
| 4 | Is this right? | every yellow or red field is confirmed or fixed and passes the checks (12-digit UTR, date not after today) |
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
