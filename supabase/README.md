# Supabase deployment notes — Golden Hour Assistant

Project: kritika079's Project (`xmltdfmchbohweeawjea`, EU North). Google and email sign-in are on. The 3 migrations below were applied here on 21 Dec 2026 (the earlier `kfcejsatyzkudxedrgpg` project is no longer used).

Settings (sign-in redirect URLs, Google provider, the `case-evidence` bucket) are recorded in `config.jsonc`. Link the CLI with `supabase link --project-ref xmltdfmchbohweeawjea`.

## Schema

- `cases` stores the owner-scoped case index and full serialized CaseFile JSON, plus queryable fields for the human-readable case ID, status, transaction, acknowledgement, deadlines, bank follow-up, victim draft fields, officer notes and history.
- `case_events` stores append-only timeline entries.
- `case_attachments` stores metadata for evidence in the private `case-evidence` Storage bucket.
- `study_runs` stores the opt-in test's fixed metrics only: language, device, proof category, durations, navigation counts and ease score. It does not store names or case text.

All four public tables have RLS. Case records, events, attachment metadata and evidence files are owner-scoped. Anonymous study inserts are allowed only with a null owner ID; authenticated study inserts must use the caller's ID. Evidence files are limited to PNG, JPEG, WebP and PDF, 5 MB per file.

## Edge Function and remaining migration

`golden-hour-api` existed only in the old `kfcejsatyzkudxedrgpg` project and is not used. Cases are stored by the Python API (`server.py`; `api/index.py` on Vercel) through `agents/shared/supabase_store.py`.

The existing app depends on project-specific Python logic in `server.py` and `agents/`: step validation, conversational intake, proof reading, triage, safety guidance, document drafting and checking, deadline calculations, voice-provider sessions and evidence validation. These remain in Python. The hybrid branch adds a caller-JWT Supabase REST adapter for case CRUD, private evidence Storage and study metrics; the browser now forwards its Supabase Auth access token to the Python API. The Edge Function is not used by this runtime.

Supabase Edge Functions run TypeScript/Deno, not the current Python server. To finish the migration without losing the existing agent behaviour, either keep the Python API on a Python-capable host and connect it securely to Supabase Postgres/Storage/Auth, or port the agent/validation modules endpoint-by-endpoint to TypeScript Edge Functions before switching the browser API client.

Never expose a Supabase service-role or secret key in browser code. The publishable key in `site/js/config.js` is intended for browser use.

## Migrations

The SQL files in `migrations/` record the schema changes applied to the active Supabase project. Check the Supabase migration history before replaying them into another environment.
## Hybrid branch

See [DEPLOYMENT_HYBRID.md](../DEPLOYMENT_HYBRID.md) and `agents/shared/supabase_store.py`. The Render blueprint is in `render.yaml`. The backend uses the caller's access token and publishable key so RLS applies; no service-role key is required. Validate the complete sign-in, case save/reopen/update/delete and evidence upload flow after deployment.
