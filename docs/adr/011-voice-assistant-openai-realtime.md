# 011. Voice assistant on the OpenAI Realtime API

Date: 18 Dec 2026 · Status: accepted

## Context
The team asked for a voice assistant people can talk to in English or Hindi, using the OpenAI Realtime API over WebRTC. The stack in `CLAUDE.md` names the Claude API for the agents; Claude has no realtime speech-to-speech API, so the voice layer uses OpenAI while the agents stay as planned.

The live app is the seven-step web app (`web/`, `server.py`). `app.py` is an older Streamlit prototype, so the assistant goes into the web app, not into a Streamlit component.

## Decision
- **Where:** a dock (`web/voice.js`, `web/voice.css`) at the bottom of the existing app, on every step. It sits beside the screens and doesn't replace them.
- **Keys:** the permanent `OPENAI_API_KEY` lives only in `.env` on the server. `POST /api/voice/session` mints a short-lived client secret (`/v1/realtime/client_secrets`, 10-minute TTL, rate-limited). The browser uses it once for the SDP exchange with `/v1/realtime/calls`.
- **Fixed on the server:** persona and safety rules (`prompts/voice_assistant.md`), the dated rulebook, the tools, the voice and the transcription model. They're bound to the secret; the browser can't change them.
- **Guide, never act:** four tools, all run in the browser through a read-only bridge (`window.GHA` in `app.js`): `get_progress`, `go_to_step` (back to a step already reached only, the same rule as the step menu), `point_to` (highlight a control), and `open_help_contacts`. No tool can fill a field, tick a box or press Continue. The server still re-checks every gate (`agents/shared/validation.py`).
- **Booth website too:** the same dock floats on the booth site (`site/`, loaded only when `server.py` serves it). It gets its own instructions (`prompts/voice_booth.md`): a guide to the project that answers from the page's own text. It shares the app's safety rules and India facts word for word. Its tools are `get_page`, `read_section`, `open_section` and `point_to`; they can only look at and move between the site's tabs.
- **Privacy:** a notice before the microphone starts. Digits after OTP/PIN/password words, and card-like or account-like numbers, are masked in the transcript. Typed messages containing them are not sent. The `get_progress` tool returns no payment details.

## Consequences
- Voice needs an OpenAI key and internet. Without a key the dock says so, and the app works as before.
- Speech goes to OpenAI. That's fine for synthetic demo cases. A real service would need a data-protection review.
- Defaults: `gpt-realtime-2.1`, voice `marin`, transcription `gpt-transcribe`. They can be changed in `.env` without code changes.
