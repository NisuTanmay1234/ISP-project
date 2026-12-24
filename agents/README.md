# Agents

One folder per agent. `coordinator.py` passes a case between them, in order (ADR 015), and every agent
hands its result on through the contracts in `shared/models.py`. Rules come only from `rules/rulebook.json`.

| Folder | What it does | Gives back | Runs on | Prompt | Tests |
|---|---|---|---|---|---|
| `coordinator.py` | Runs a case through the agents: intake → triage → guidance, then review, documents and advice | the reply, fields, urgency, guidance | code | | `tests/test_coordination.py` |
| `intake/` | The Step 1 conversation: reads each answer, asks one question at a time, answers questions (fixed answers, else the `rag` assistant) and everyday replies, hides any OTP, never invents | fields with a status for the review screen | code rules + local AI for unclear answers (4 s at most) | `prompts/intake.md` | `tests/test_intake.py` |
| `triage/` | Scam type, urgency (hours since the loss, threatened or not) and which rules apply | `TriageResult` | rules + local AI suggests the type for "Other" | `prompts/triage.md` | `tests/test_agents.py` |
| `guidance/` | What to do right now for this kind of scam, checked sentence by sentence for unsafe wording | `Guidance` | fixed, reviewed sentences | | `tests/test_coordination.py` |
| `review/` | Checks the incident summary before the person confirms it: missing, unlikely or clashing details | `ReviewIssue` list | code | | `tests/test_coordination.py` |
| `documents/` | What to keep ready for this kind of scam; checks and stores uploaded proof | checklist, `Attachment` | code | | `tests/test_coordination.py` |
| `drafting/` | `drafter.py` writes the call script, complaint fields and bank letter; `prechecks.py` and the separate `checker.py` call verify them | `DraftPack`, `CheckResult` | rulebook templates + local AI for the story parts; the checker is always a separate call | `prompts/drafter.md`, `prompts/checker.md` | `tests/test_prechecks.py`, `tests/test_letter_templates.py`, `tests/test_agents.py` |
| `rag/` | The question assistant (#109): `assistant.py` answers one question (`/api/ask`) as an `Answer`, with citations, values filled by code, general-help mode and refusals, every AI answer checked by code; `retrieve.py` finds knowledge-base passages (keyword search, plus Gemini meaning search when `embed` has a key); the rules period comes from the transaction date (tracker) | `Answer` | Gemini (`rag` key) + code checks; else the best passage word for word; optional Gemini embeddings (`embed.py`) | `prompts/rag.md` | `tests/test_rag_retrieval.py`, `tests/test_rag_assistant.py` |
| `tracker/` | Deadlines, reminders, restoration and escalation dates | dates on the `CaseFile` | plain code, never AI | | `tests/test_tracker_deadlines.py` |
| `voice/` | Server side of the voice assistant (local engine, AnveVoice, OpenAI Realtime); guides only, never fills or continues | session settings | the chosen provider | `prompts/voice_*.md` | `tests/test_voice.py` |
| `shared/` | `models.py` (the contracts), `llm.py` (the AI client: Gemini with one key per agent, else the local model; ADR 023, 025), `demo.py` (code stand-ins and reference data: scam types, banks, SMS reader, templates), `validation.py` (step gates, also enforced by the server), `study.py` (the timed test) | | | | `tests/test_models.py`, `tests/test_validation.py`, `tests/test_study.py`, `tests/test_reader_accuracy.py` |

Import an agent by its folder, for example `from agents.intake import intake` or `from agents.shared import demo, llm`.
