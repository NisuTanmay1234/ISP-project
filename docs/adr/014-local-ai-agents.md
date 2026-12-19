# 014. Extractor, Triage, Drafter and Checker on a free local model

Date: 19 Dec 2026 · Status: accepted (the Anthropic agents in DESIGN.md stay possible; nothing paid is required)

## Context
The Evidence tab said "the AI agents are not built yet": code templates stood in for the Triage, Drafter and Checker.
The team has no paid API budget, and the Mac already downloads a Qwen3 model for the local voice engine (ADR 013).

## Decision
- **Server:** `mlx_lm.server` (mlx-lm, MIT) with the same Qwen3 4-bit model, started by `scripts/local_voice/run.sh`
  on `127.0.0.1:8766`. `agents/llm.py` talks to it with OpenAI-compatible Chat Completions and only accepts a
  localhost address (`LOCAL_LLM_URL`).
- **Extractor** (`agents/extractor.py`, added 19 Dec): the code reader (`agents/demo.read_sms`) always runs; the AI reads
  the same SMS or screenshot text, and only values actually printed in the evidence are kept. Where the two differ, or
  only the AI found a field, it is marked "Check" for the person to confirm.
- **Triage** (`agents/triage.py`): the code rules stay in charge. The AI only suggests a scam type when the person
  chose "Other" and wrote what happened.
- **Drafter** (`agents/drafter.py`): writes only the story parts (the NCRP description and the letter's opening
  paragraph) from the confirmed facts. Every number, the UTR, dates and the safety text stay in the code template.
- **Checker** (`agents/checker.py`): always a separate call from the Drafter. Code checks run first
  (`agents/prechecks.py`): the confirmed amount and UTR must be present, any other amount or 12-digit number is
  flagged unless the person wrote it, and OTP/PIN/fee requests or promises of recovery are refused.
- **Flow:** Drafter → code checks + AI Checker → one redraft with the problems listed → otherwise the fixed template.
  If the local AI is not running or replies badly, the app uses the template and says so on step 6.

## Consequences
- ₹0 to run; case details never leave the laptop.
- Quality depends on the Mac's model size. The code checks, not the AI, decide whether a draft can be shown.
- Without `run.sh` the app works exactly as before (templates + code checks).
- Tests use recorded fake replies (`tests/test_agents.py`); they need no model.
