# 015. AI-first Step 1, no 1930 requirement, and how the agents work together

Date: 19 Dec 2026 · Status: accepted (replaces the "Call 1930 now" first screen; keeps every other gate)

## Context
The first screen made the person tick "I have called 1930" before anything else, and step 5 required the
14-digit acknowledgement number. The team decided the assistant should be the first point of help: people
can use Golden Hour Assistant before, during or after reporting. 1930 and cybercrime.gov.in stay the only
official channels, and the app keeps telling people to use them, especially when money left recently.

## Decision
**Step 1** is a conversation (typed or spoken, English or Hindi) and then an incident summary the person
reviews, edits and confirms. Confirmation (`start.details_confirmed`) is the step's only requirement, checked
by the server (`agents/shared/validation.py`). The 1930 tick is gone; the acknowledgement number is optional on step 5
and can be added later from the case page ("Update case" → "I reported it").

**Agents** (all free, behind the scenes; customers never see their names). The coordinator
(`agents/coordinator.py`) passes each case between them through the pydantic contracts in `agents/shared/models.py`:

| Responsibility | Module | What it does |
|---|---|---|
| Conversational intake + information extraction | `agents/intake/intake.py` | One question at a time; reads each answer (rules, plus the free local AI for unclear answers); asks again when unclear; asks which value is right when two answers contradict; never keeps an OTP/PIN; never invents a value |
| Scam classification | `agents/triage/triage.py` | Scam type, coercion, urgency (hours since the payment), rule regime |
| Guidance and safety | `agents/guidance/guidance.py` | What to do now for this scam and urgency; every reply passes a safety check (no secret requests, no promises, no "we reported") |
| Review and validation | `agents/review/review.py`, `agents/shared/validation.py` | Errors that block confirmation, warnings that don't; server-side gates for every step |
| Document assistance | `agents/documents/documents.py` | What to keep ready for this scam; uploads checked by content (PNG, JPEG, WebP, PDF), size and count; stored, never "verified" |
| Report preparation | `agents/shared/demo.py` (templates from the rulebook), `agents/drafting/drafter.py` + `agents/drafting/checker.py` (local AI with a separate checker), `agents/drafting/prechecks.py` | Call script, NCRP fields, bank letter, restoration and escalation letters, downloadable case summary |
| Workflow | `agents/shared/validation.py`, `agents/tracker/tracker.py`, `web/app.js` gates | Progress, back/forward navigation, deadlines, saved cases |

**Voice** uses the browser's own speech recognition and speech synthesis (Chrome, Edge, Safari): listening,
thinking and speaking states, a microphone level meter, interrupt ("Stop speaking"), "End conversation", and a
Type/Talk switch. No paid API.

## Consequences
- Nobody is blocked for not having called 1930; the guidance and the "not reported yet" deadline row keep the
  official channels in front of them.
- In Chrome, speech recognition is processed by Google's service; the PaiseBodyguard voice dock (ADR 011–013)
  stays separate and only appears when configured.
- Uploaded files stay on the server's disk under `cases/uploads/` (git-ignored), like saved cases.
