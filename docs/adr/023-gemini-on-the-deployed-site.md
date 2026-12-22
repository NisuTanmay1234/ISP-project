# ADR 023: Gemini for the agents on the deployed site

Date: 22 Dec 2026 · Status: accepted

## Context
The agents' AI (Triage, Drafter, Checker, and the intake's harder questions) used only a free model running on
the team's own laptop (ADR 014). The deployed site on Vercel has no such model, so it always used the code
stand-ins. Our supervisor asked for the agents to run with an API key after deployment.

## Decision
- `agents/shared/llm.py` uses Google Gemini when `GEMINI_API_KEY` is set, through Gemini's OpenAI-compatible API
  (plain `urllib`, no new dependency). Default model `gemini-2.5-flash-lite` (free tier); `GEMINI_MODEL` overrides it.
- The key is set only in the host's settings (Vercel → Settings → Environment Variables), never in code or Git.
- Without the key nothing changes: the local model if it is running, otherwise the code stand-ins.
- Any Gemini failure (no network, slow, the free tier's daily limit) raises `LLMUnavailable`, so the agents fall
  back to their tested code stand-ins. Requests time out after 25 s to fit a serverless function.
- `/api/config` reports `ai`: `"gemini"`, `"local"` or `null`, so the team can see which one the live site uses.

## Consequences
- With a key, case details (never OTPs/PINs, hidden first) go to Google; PRIVACY.md says so.
- The Checker stays a separate call from the Drafter, and dates stay in plain code (tracker.py), as before.
