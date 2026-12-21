# Hybrid runtime contract

- Python 3.11 service: existing `server.py` and `agents/` remain authoritative.
- Supabase Auth: user identity; the API must validate every bearer token server-side.
- Supabase PostgREST: use the publishable key plus the caller's JWT so RLS remains effective.
- Supabase Storage: private `case-evidence` bucket; upload object paths must begin with the authenticated user's UUID.
- No service-role key is needed for normal user-owned operations.

Do not treat local `cases/*.json` files as durable storage on Render. Complete the authenticated persistence adapter and integration tests before considering the hosted app production-ready.
