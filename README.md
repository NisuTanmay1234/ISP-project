# Golden Hour Assistant

Helps someone who has just lost money to an online payment scam: they talk to an AI assistant (voice or text, English or Hindi), confirm a structured incident summary, and get guidance on what to do now, the details for 1930 and cybercrime.gov.in, a bank dispute letter, a deadline tracker and a case summary. It never files, calls or contacts a bank for anyone, and never asks for an OTP or PIN. How the agents work together: [ADR 015](docs/adr/015-ai-first-step-1-and-agent-coordination.md). [ADR 016](docs/adr/016-natural-step-1-conversation.md) makes the conversation more natural: urgent advice first, amounts in words, answers to questions, empathy, natural speech and interrupting by voice.

It is an 8-day student demo (16–23 Dec 2026) on **synthetic cases only**, not a live service.

**Watch the 3-minute demo:** [docs/demo/golden-hour-demo-3min.mp4](docs/demo/golden-hour-demo-3min.mp4) (1280×720, captions burned in: first screen with “Call 1930 now”, the conversation, review, proof, call script and call companion, checked documents, the case with deadlines and letters, then the Streamlit app).

Booth website: [`site/`](site/README.md) · Design: [docs/DESIGN.md](docs/DESIGN.md) · Rules for contributors and Claude Code: [CLAUDE.md](CLAUDE.md) · Public links: [how to switch them on](#public-links)

Progress by milestone: [docs/MILESTONES.md](docs/MILESTONES.md).

## Quick start (Mac, Linux or Windows)

Needs Python 3.9 or newer (the one that comes with macOS works). No API key or account is needed for the demo.

```bash
git clone https://github.com/NisuTanmay1234/ISP-project.git
cd ISP-project
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # or just: pip install pydantic pytest  (enough for the web app)
```

**Web app (the full version, with voice):**

```bash
python3 server.py
```

Then open **http://localhost:8000**: one website with the project showcase and, under **Get help**, the working assistant (the app on its own is at http://localhost:8000/app/). Stop it with Ctrl+C. Use `python3 server.py --port 8080` if 8000 is taken.

**Streamlit app (simpler, no voice; the same agents):**

```bash
streamlit run app.py             # opens http://localhost:8501
```

### Talking to the Step 1 assistant (free, no key)

The Step 1 conversation can be typed or spoken. Speaking uses the browser's own speech recognition and speech
synthesis (Chrome, Edge, Safari): no account, no key, no cost ([ADR 015](docs/adr/015-ai-first-step-1-and-agent-coordination.md),
[ADR 016](docs/adr/016-natural-step-1-conversation.md)). In Chrome, the browser sends the audio to Google's speech service.
The voice intake from issue #35 was built this way, **without Sarvam AI**: there is no Sarvam key to set up, and
`server.py` calls no paid service.

**Hands-free** ([ADR 019](docs/adr/019-hands-free-step-1.md)): on Step 1, tap **Talk hands-free** once (the browser
needs one tap to use the microphone and to speak). From then on there is nothing to tap: the assistant says its
question, listens when it has finished speaking, sends your answer about 1.3 seconds after you stop talking, and says
the next question, until it has what it needs. Then tap “Review my details”; the details count only after you check
them and press “Confirm details”, as before.

- **Pause** stops listening (Resume asks the last question again); **Stop** goes back to typing. Typing at any moment
  stops the listening and sends what you typed; hands-free carries on after the reply.
- If it hears nothing, it says “Sorry, I didn't catch that. Please say it again, or type it.” and listens once more;
  after a second silence it pauses and puts the cursor in the typing box.
- It listens in the language chosen at the top (English or हिंदी). Never say an OTP or PIN; if one is said, it is hidden
  in the captions and in the chat, as when typed.
- Browsers: Chrome, Edge and Safari (desktop and phone). Firefox has no speech recognition, so it shows typing with a
  note; a blocked or missing microphone also falls back to typing. Chrome and Edge send the audio to Google's or
  Microsoft's speech service; Safari uses Apple's.

The optional voice assistant **PaiseBodyguard** (a separate talking guide that explains scams and the steps) has three
providers, chosen with `VOICE_PROVIDER` in `.env`: `local` (free, on a Mac), `anvevoice` (free plan) or `openai` (paid).
With none set up, the app works the same without it.

### Voice assistant: free and local (recommended)

PaiseBodyguard can run **entirely on your Mac** with free, open-source models (Hugging Face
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

A talking assistant, **PaiseBodyguard**, can answer questions out loud in English or Hindi on the app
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

### Results

[docs/results/RESULTS.md](docs/results/RESULTS.md) gives every success measure in `docs/DESIGN.md` with its target,
the measured value and how it was measured, each marked MEASURED, TARGET-ONLY or NOT MEASURED. Regenerate it before
the demo with `python3 scripts/results_report.py --browser` (`--browser` also times a scripted run in Chromium).

### The seven steps

The web app (`web/`, served by `server.py`) follows the v2 wireframes in `docs/wireframes/`. Its home screen offers **Call 1930 now** (free, 24 hours; a plain `tel:1930` link, never a gate) above **Talk to PaiseBodyguard** (PR #55, ADR 017, proposed). Then:

| Step | Screen | You can't continue until… |
|---|---|---|
| 1 | Talk to PaiseBodyguard (typed or spoken, English or Hindi), then the incident summary | you review the summary, fix anything marked in red and press “Confirm details” (calling 1930 is never required) |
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

“Today” is always the real date and time in India, and the sample cases are dated a day or two before it. The rules follow
the payment date: before 1 Jan 2027 the 2017 RBI circular applies, from then on the 2027 rules (ADR 020).

## Settings (`.env`, optional)

Nothing needs a key. `.env` only chooses the voice assistant and the optional free local AI:

```bash
cp .env.example .env             # then edit VOICE_PROVIDER, ANVEVOICE_EMBED_ID, LOCAL_AI, …
```

The Triage, Drafter and separate Checker run on a free local model when `scripts/local_voice/run.sh` is running
([ADR 014](docs/adr/014-local-ai-agents.md)); otherwise fixed templates and code checks stand in. No Anthropic key is
used by the current code (on the deployed site, `GEMINI_API_KEY` switches the agents to Google Gemini: ADR 023; each agent can have its own key, `GEMINI_API_KEY_<AGENT>`: ADR 025).
Never commit `.env` or any key. If a key leaks, revoke it at once.

## Run

```bash
python3 server.py      # the website at http://localhost:8000 (the app alone at /app/)
streamlit run app.py   # the simple Streamlit version (no voice) at http://localhost:8501
python3 -m pytest -q   # the tests
```

## Tests

```bash
python3 -m pytest -q             # 500+ tests, about 15 s, no network or key needed
```

Browser tests (need Node.js and Playwright: `npm install -g playwright && npx playwright install chromium`). Start
`GHA_TEST_NOW=2027-01-06T10:30 python3 server.py` first (or `--port N` and `BASE=http://localhost:N`), then the tests below.
They expect that fixed date; only `real_date_e2e.js` runs against a plain `python3 server.py`. The hosted site ignores `GHA_TEST_NOW`.
Started without it, those suites stop at once with `NOT RUN` and say so (exit code 2) instead of failing part-way.
The voice suites need their own server setting: `VOICE_PROVIDER=openai` for `voice_e2e.js`, `VOICE_PROVIDER=anvevoice ANVEVOICE_EMBED_ID=…` for
`anvevoice_e2e.js`, and the local engine (`scripts/local_voice/run.sh`, a Mac) for `local_voice_e2e.js`.

| Test | Checks |
|---|---|
| `node tests/e2e/journeys_e2e.js` | Eight customer journeys end to end (UPI scam, unauthorised debit, no UTR, missing answers, corrections, Hindi, voice and text, going back), the website's embedded assistant, phone and desktop layouts |
| `node tests/e2e/intake_e2e.js` | Step 1 conversation, review, editing and confirming |
| `node tests/e2e/voice_turns_e2e.js` | Talk mode turn-taking with stand-in speech services |
| `node tests/e2e/handsfree_e2e.js` | Hands-free Step 1: several turns with no taps, silence, Pause/Resume, typing mid-listen, OTP hidden, fallbacks, Hindi, Confirm still a real click |
| `node tests/e2e/chat_screen_e2e.js` | On an emulated phone: the chat stays at the newest message, typing is not interrupted, the keyboard never opens by itself |
| `node tests/e2e/sarvam_e2e.js` | The optional Sarvam voice with stand-ins: recording, speaking, falling back to the browser |
| `node tests/e2e/static_site_e2e.js` | The website on GitHub Pages: “Talk to the assistant” goes to the live site, or shows the recorded walkthrough if it is unreachable |
| `node tests/e2e/site_3d_e2e.js` | The website's 3D design: every page, menu, tab and form, 360 to 1920 px, touch scrolling, with motion off and without WebGL |
| `node tests/e2e/save_case_e2e.js` | Saving a made-up case on the hosted setup: no call, sign in at the last step, back to the same case (starts its own server and a stand-in Supabase) |
| `node tests/e2e/real_date_e2e.js` | With the real clock: today's date in India, examples never in the future, a time later today is asked about in the chat |
| `node tests/e2e/screenshot_e2e.js` | A synthetic screenshot read in the browser (needs internet for tesseract.js) |
| `node tests/e2e/mask_e2e.js` | Account masking in the browser matches Python |
| `node tests/e2e/study_e2e.js` | The booth timed test |
| `node tests/e2e/anvevoice_e2e.js`, `voice_e2e.js`, `local_voice_e2e.js` | The PaiseBodyguard providers (see the voice sections above) |

A test with real voices and phones: [docs/testing/real-voice-test.md](docs/testing/real-voice-test.md).

## Safety rules

- Only synthetic data: never real screenshots, account numbers, UTRs, UPI IDs, OTPs or PINs.
- The app never files a complaint, calls anyone, freezes or moves money, asks for an OTP, PIN, password or fee, or promises recovery. 1930, cybercrime.gov.in, the bank and the police are the only official channels, and the app keeps pointing to them.
- An OTP or PIN typed by mistake is hidden (`••••`) before anything is stored or drafted; account and phone numbers are masked to the last 4 digits.
- No step can be skipped: every gate in `agents/shared/validation.py` is checked by the server as well as the browser. The voice assistant can explain and guide, never fill, tick or continue; the app ignores clicks and typing that don't come from a real person.
- Deadlines are plain code (`agents/tracker/`), rules come from the dated `rules/rulebook.json`, and every draft is checked by a separate checker.
- Keys stay in `.env` (git-ignored); only the public AnveVoice embed id reaches the page.

## Demo mode

The app runs with no API key: try the sample cases, paste a bank SMS, or type the details.
When the local AI is not running, `agents/shared/demo.py` stands in for the agents (an SMS and
screenshot reader, simple triage rules and fixed draft templates), and `agents/drafting/prechecks.py` checks every draft
for the confirmed amount and UTR and for unsafe wording. Deadlines come from
`rules/rulebook.json`, checked against the RBI and MHA documents on 19 Dec 2026.

## Public links

Both links are free and need the repository owner's login once. Both publish the `main` branch, so merge the
finished work into `main` first.

### The booth website on GitHub Pages

The workflow `.github/workflows/pages.yml` (“Deploy booth site to GitHub Pages”) publishes the `site/` folder. Its
recent runs failed only because Pages is not switched on for the repository yet. To fix it (about 2 minutes):

1. On GitHub, open the repository → **Settings** → **Pages** (left menu, under “Code and automation”).
2. Under **Build and deployment** → **Source**, choose **GitHub Actions**.
3. Open the **Actions** tab → **Deploy booth site to GitHub Pages** → the latest run → **Re-run all jobs**
   (or **Run workflow** on `main`).
4. When it turns green, the site is at **https://nisutanmay1234.github.io/ISP-project/**. Every push to `main` that
   changes `site/` updates it.

GitHub Pages only serves static files, so there “Talk to the assistant” goes to the live site (`liveAppUrl` in `site/js/config.js`); if it is unreachable, the recorded walkthrough is shown. "Try it" uses a simpler in-browser
copy of the sample cases instead of the live assistant; the live app needs `python3 server.py` (or the Streamlit link).

### The Streamlit app on Streamlit Community Cloud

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
3. Fill in: **Repository** `NisuTanmay1234/ISP-project`, **Branch** `main`, **Main file path** `app.py`. Use `app.py`, not `server.py`: Streamlit can't host the web server (if `server.py` is picked by mistake it now opens the Streamlit app instead of crashing, issue #61).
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
- "Today" is the real date in India, like `server.py`; the rules follow the payment date.
- Only synthetic data. Never put a real `.env`, key or bank detail in the repository; any future key goes under
  **Secrets** in the app's settings (the local `.streamlit/secrets.toml` is git-ignored).
- Free apps go to sleep after a few days without visitors; the first visitor then clicks **Yes, get this app back
  up!** and waits a minute.

## Demo video

[docs/demo/golden-hour-demo-3min.mp4](docs/demo/golden-hour-demo-3min.mp4): about 3 minutes, H.264, under 4 MB, on
synthetic case “Fake KYC call” (₹48,500, HDFC). It was recorded with Playwright and captioned with ffmpeg by
`scripts/demo_video/`. To record it again (needs Node.js, Playwright, ffmpeg and the Inter font):

```bash
python3 server.py --port 8741                                      # window 1
streamlit run app.py --server.port 8742 --server.headless true     # window 2
node scripts/demo_video/record.js
python3 scripts/demo_video/make_video.py docs/demo/golden-hour-demo-3min.mp4
```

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
│   ├── demo_video/        # records and captions the 3-minute demo video
│   ├── reader_eval.py · study_report.py          # accuracy and timed-test reports
│   ├── results_report.py                         # docs/results/RESULTS.md: measured vs target
│   ├── anvevoice_knowledge.py                    # knowledge file for the AnveVoice widget
│   ├── i18n/              # Hindi text for the app and website (build.py makes the files)
│   └── local_voice/       # free local voice engine and AI on a Mac (setup_mac.sh, run.sh)
├── tests/                 # pytest (python3 -m pytest)
│   └── e2e/               # browser tests (python3 server.py, then node tests/e2e/<name>.js)
│
├── docs/
│   ├── DESIGN.md · MILESTONES.md · RETROSPECTIVE.md
│   ├── adr/               # decisions, 011 onward
│   ├── demo/              # the 3-minute demo video
│   ├── research/          # product report, product ideas, research notes
│   ├── results/           # RESULTS.md: measured vs target for each success measure
│   ├── review/            # Hindi review sheets, rulebook source check
│   ├── testing/           # booth timed test: how to run it, results
│   ├── anvevoice/ · wireframes/
│
├── cases/                 # saved cases and uploads (git-ignored)
└── study/                 # timed-test results (git-ignored)
```

## Contributing

Pick an open issue, write your name on it, work on a branch named `issue-N`, and open a pull request that says `Closes #N`. Another member reviews before merging.
