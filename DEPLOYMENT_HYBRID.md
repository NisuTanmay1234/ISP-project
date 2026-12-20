# Golden Hour Assistant — hybrid deployment

This branch prepares a Python web service for Render. The Python agents remain the source of truth for intake, validation, triage, drafting and deadline logic. Supabase remains the identity, database and private evidence-storage layer.

## Render

1. Create a new **Web Service** from this repository and choose branch `hybrid-supabase-backend`.
2. Render detects `render.yaml`. Confirm the Python runtime and Singapore region.
3. Add the environment values in Render:
   - `SUPABASE_URL`: `https://kfcejsatyzkudxedrgpg.supabase.co`
   - `SUPABASE_PUBLISHABLE_KEY`: the project's publishable key (server-side config only; never a service-role key)
   - `ANTHROPIC_API_KEY`: optional; without it the existing code/template fallback remains active.
4. Deploy and verify `/api/config`.

The service binds to Render's `PORT` and serves the app and API from one origin. The browser therefore calls relative `/api/*` URLs.

## Supabase security model

- Browser: Supabase Auth session + publishable key.
- Python API: receives the user's bearer access token and validates it with Supabase Auth.
- Database and Storage: requests are made with the same user's JWT and publishable key, so existing RLS policies remain in force.
- Never configure `service_role`, `sb_secret_*`, database passwords, or Anthropic keys in browser JavaScript or GitHub.
- Cases and evidence must be owner-scoped. Do not enable public access to `case-evidence`.

## Important current status

The hybrid adapter is now wired into the Python API for authenticated case create/read/update/delete, private evidence upload and deletion, and privacy-minimised study metrics. When Supabase environment variables are absent, local development retains the JSON/CSV fallback. The existing Supabase Edge Function `golden-hour-api` remains separate and is not used by this Python runtime. The integration still needs an end-to-end test with a real signed-in account and evidence file before production use.

This deployment manifest is preparation, not a live Render deployment. A Render account connection and deployment approval are still required.
