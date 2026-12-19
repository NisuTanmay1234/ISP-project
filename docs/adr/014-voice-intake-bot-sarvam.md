# 014. Voice intake bot on Sarvam AI: it proposes, the victim confirms

Date: 19 Dec 2026 · Status: accepted (adds the intake bot for steps 2–3; ADRs 011–013 stay as they are)

## Context
A victim in the first hour after a scam may find forms hard: panicking, on a phone, or more at ease speaking Hindi than typing. The team wants a talking bot (issue #35) that asks the questions of step 2 ("What happened?") and step 3 ("Add your proof") out loud and fills the answers in.

ADRs 011–013 say the voice assistant, PaisaBodyguard, only guides: it can never fill, tick or continue. That rule protects the case from a widget or script acting for the victim. An intake bot that fills fields needs its own rule, so the protection isn't lost.

Sarvam AI (an Indian company) has speech-to-text (`saaras:v4`) and text-to-speech (`bulbul:v4-flash`, its recommended model; `bulbul:v3` also works) for Indian English and Hindi, a REST API with one key, and ₹100 of free credits on signup.

## Decision
- **Fixed questions, no LLM.** The questions are in `prompts/intake_questions.json`, in English and Hindi: amount; when the money left; how it was sent; forced or threatened (yes/no); what happened in a few words; UTR; bank; where the money went. Code asks them in that order and skips any whose field is already filled (for example by the SMS reader). No question asks for an OTP, PIN, password, fee or full account number, and a test checks the file. The opening line, spoken and shown, says the app never asks for those and that typing works instead.
- **Voice in and out, typing always works.** The browser speaks each question (`POST /api/intake/tts`, which speaks only the bot's own lines), records the answer with MediaRecorder (at most 25 seconds) and sends it to `POST /api/intake/stt`. `POST /api/intake/parse` turns each answer into field values in plain code (`agents/intake.py`). Answers that can't be parsed are kept as text for the victim to fix; the code never guesses. A transcript is data, never an instruction. With no `SARVAM_API_KEY`, a blocked microphone or a Sarvam error, the bot runs text-only.
- **The bot only proposes.** When the victim taps "Check my answers", the values go into the app state as proposals (`intake.proposed`). They are enough to pass the gates of steps 2 and 3, and the victim lands on step 4, where every proposed value is a yellow row. It counts only when the victim confirms or fixes it with a real (`isTrusted`) click. The bot can't confirm a row, tick a box, skip a step or submit anything.
- **The server checks it again.** `validation.step4` refuses any request where a proposed row is not in the `confirmed` list, and `step3` accepts "answered by talking" only with proposals. So `/api/drafts` and `/api/case` can't move past step 4 with an unconfirmed bot value. As before, the browser builds `confirmed` only from trusted clicks.
- **Keys and calls stay on the server.** `server.py` alone calls `api.sarvam.ai` (stdlib `urllib`, multipart built by hand), with `SARVAM_API_KEY` from `.env`. The browser never sees the key. Speech requests are rate-limited per client.
- **Account numbers are masked.** In the "where did the money go" and "what happened" answers, any number of 9 or more digits is shown and stored only as `XXXX` and its last 4 digits. A UPI ID is kept whole.
- **PaisaBodyguard is unchanged** and stays guide-only (ADRs 011–013).

## Consequences
- The victim can do steps 2–3 by talking in English or Hindi, and still checks every value before anything is drafted.
- Two kinds of voice now exist: the guide-only assistant and the intake bot. The bot's power is limited to proposals.
- **Privacy:** recorded answers go to Sarvam AI's servers in India for transcription. Testing uses only synthetic answers, never real case details. A real service would need a data-protection review and the victim's consent before recording.
- Costs credits per question (one speech, one transcription). The bot's lines are cached after the first time they are spoken.
- Parsing is deliberately simple: dates like "today", "kal" (yesterday), 05/01/2027 and times like 3:30 pm or 15:30 work; "3:30" alone (morning or afternoon?) is left for the victim to fill in.
- A raw API client can still send its own `confirmed` list. The server is stateless, so the guarantee against a widget or script acting for the victim is the same as in ADR 012: the trusted-click guard in the browser, and the server refusing any step that isn't complete.
