# 012. AnveVoice as the default voice assistant

Date: 19 Dec 2026 · Status: accepted (replaces ADR 011's OpenAI dock as the default; that dock stays available)

## Context
The team wants a free talking assistant. The OpenAI Realtime dock (ADR 011) needs a paid OpenAI account. AnveVoice (anvevoice.app) offers a free plan: 1 assistant, 1 website, 50,000 tokens a month. It's added to a page with one script tag and configured in its own dashboard.

Checked on 19 Dec 2026:
- The documented script URL (`/voice-assistant-embed.js`) returns 404. The working loader is `https://anvevoice.app/embed.js?embedId=<uuid>`, which redirects to a script generated for each assistant.
- The embed ID is a public identifier; no secret is needed in the page.
- Its agent can click, fill forms and navigate (tools `click_element`, `fill_form_field`, `navigate_to_url`). These are off by default and switched on in the dashboard.

## Decision
- `VOICE_PROVIDER` in `.env` chooses the assistant: `anvevoice` (default), `openai` or `none`. `ANVEVOICE_EMBED_ID` holds the ID; the whole pasted tag is accepted, and anything that isn't a UUID is refused.
- `GET /api/voice/loader.js` writes the loader for the chosen provider. The app and the booth website both include it, so the ID lives only in `.env`. The site leaves it out on static hosts.
- Behaviour lives in the AnveVoice dashboard: `docs/anvevoice/system-prompt.txt` and the knowledge file `docs/anvevoice/golden-hour-guide.md`. The knowledge file is generated from the rulebook and the measured results by `scripts/anvevoice_knowledge.py`.
- **Only a person can move the case forward.** `app.js` drops click, input, change, submit and keydown events that aren't `isTrusted`, and redraws the screen to undo any value a script set. A third-party widget's DOM actions therefore can't tick, fill, choose or continue, even if its tools are switched on. The server still re-checks every gate.

## Consequences
- The steps don't depend on AnveVoice. Without an ID, nothing loads and everything works as before.
- AnveVoice can't read the app's progress the way PaisaBodyguard's tools did. It can read the visible page if `get_page_content` is on, and relies on the knowledge file for the step rules.
- Speech goes to AnveVoice's servers. Which providers they use, and how long they keep recordings, isn't stated publicly. That's fine for a demo on synthetic data; a real service would need a data-protection review.
- Free-plan tokens run out after roughly 20–60 conversations a month (AnveVoice's own figures disagree).
- Automated tests must type into date fields rather than set them by script, because scripted input is now ignored.
