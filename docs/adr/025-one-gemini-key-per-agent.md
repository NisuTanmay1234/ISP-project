# ADR 025: One Gemini key per agent

Date: 22 Dec 2026 · Status: accepted · Issue #109

## Context
ADR 023 gave all agents one shared `GEMINI_API_KEY`. With the RAG assistant (#109) more agents call the model.
One shared free-tier key means one busy agent can use up the daily limit for all of them, and the Drafter and
the Checker that checks it would run under the same key, quota and logs.

## Decision
- The AI-using agents are `intake`, `triage`, `drafter`, `checker`, `rag` and `embed` (`llm.AGENTS`).
- Each reads its own key, `GEMINI_API_KEY_<AGENT>` (e.g. `GEMINI_API_KEY_CHECKER`), and falls back to the
  shared `GEMINI_API_KEY` when its own isn't set. It never borrows another agent's key.
- The embed agent also reads `GEMINI_API_KEY_EMBEB`, the name the key was saved under on Vercel (`llm.ALIASES`).
- Model names get retired (on 22 Dec 2026 `gemini-2.5-flash-lite` answered HTTP 404 on the live site, so every
  agent quietly used its code stand-in). On a 404, unless the owner set `GEMINI_MODEL*`, the server lists the models
  the key may use, picks the newest stable flash-lite (else flash; `llm.pick_model`), remembers it and retries once.
  The embedding model is found the same way. `/api/config` shows `ai_model` (a name, never a key).
- The model can be changed per agent with `GEMINI_MODEL_<AGENT>`, else `GEMINI_MODEL`, else the default.
- Every call names its agent: `llm.chat(..., agent="checker")`, `llm.available("drafter")`.
- AI drafts are made only when both the Drafter and the Checker have a model; otherwise the tested templates
  are used, so a draft is never shown without the separate Checker call.
- `/api/config` reports per agent `{"on": true/false, "key": "own" | "shared" | null}` and
  `ai_checker_shares_drafter_key`, never a key. Keys are never logged or sent to the browser.
- A busy-server reply from Google (HTTP 500, 502, 503, 504) is tried once more after 0.8 s (`llm.send`), for every
  agent and for embeddings. Not a timeout (the time is used up) or 429 (the quota is used up). `X-Agents` shows it
  as `retried=<agent>`.
- A quota or network error still raises `LLMUnavailable`, so only that agent falls back to its code stand-in.

## Consequences
- The owner adds the keys in Vercel → Settings → Environment Variables. The `.env.example` lists them all.
- Old setups with only `GEMINI_API_KEY` keep working unchanged.
