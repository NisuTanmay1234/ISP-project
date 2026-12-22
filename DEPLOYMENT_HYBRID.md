# Golden Hour Assistant — Vercel + Supabase deployment

The Python agents remain the source of truth for intake, validation, triage, drafting and deadline logic. Vercel hosts the frontend and the Python FastAPI-compatible adapter; Supabase provides authentication, the database and private evidence storage.

## Vercel project

1. Link the GitHub repository `NisuTanmay1234/ISP-project` to the existing Vercel project `isp-project`.
2. Set the deployment branch to `vercel-supabase-deploy` for preview validation. Do not promote to production until the tests below pass.
3. Keep the project root at the repository root.
4. Vercel detects the FastAPI app in `api/index.py`. The adapter is deployed as a Python Function.
5. The app's existing `server.py` handler remains the route/business-logic implementation. `app.py` adapts incoming ASGI requests to that handler.

## Required Vercel environment variables

Set these for Preview, Production and Development:

- `SUPABASE_URL`: `https://xmltdfmchbohweeawjea.supabase.co`
- `SUPABASE_PUBLISHABLE_KEY`: the project's publishable key (server-side environment variable; never a service-role key)

Optional, only if you intentionally enable the matching feature:

- `GEMINI_API_KEY`: the agents' AI (Triage, Drafter, Checker; ADR 023). Without it, the code/template fallback stays active. Optional `GEMINI_MODEL` (default `gemini-2.5-flash-lite`).
- Voice provider credentials and `VOICE_PROVIDER`: optional. Persistent/local voice session endpoints may not be suitable for serverless execution; validate provider-specific behavior separately.

Never configure `service_role`, `sb_secret_*`, database passwords, or Anthropic keys in browser JavaScript or GitHub.

## Supabase security model

- Browser: Supabase Auth session + publishable key.
- Python API: receives the user's bearer access token and validates it with Supabase Auth.
- Database and Storage: requests are made with the same user's JWT and publishable key, so existing RLS policies remain in force.
- Cases and evidence remain owner-scoped. Keep the `case-evidence` bucket private.

## Routes and static files

The adapter preserves the existing `/api/*` routes and serves the public site from `site/` plus the working app from `web/`. The frontend uses same-origin relative API requests.

## Validation before production

1. Confirm the Vercel preview deployment is READY.
2. Check `/api/config` returns the app configuration.
3. Sign up/sign in and confirm the session is available to the embedded `/app/` flow.
4. Create, reopen, update and delete a test case using a signed-in account.
5. Upload and remove a small supported evidence file; verify it remains in the private bucket.
6. Check that one user's account cannot read another user's cases or evidence.
7. Test intake, drafts, advice, study metrics and voice independently.

The Supabase Edge Function `golden-hour-api` is separate and is not the Python runtime used by this deployment. A successful Vercel build alone does not mean every agent, voice feature or authenticated flow has passed end-to-end testing.
