# API service

FastAPI service for the Oyo Youth Appreciation & Civic Participation platform.

## Run locally
1. Create a PostgreSQL database.
2. Copy `.env.example` to `.env` and set `DATABASE_URL`, `ADMIN_TOKEN` and `APP_ALLOWED_ORIGINS`.
3. Install `requirements.txt`.
4. Run `uvicorn main:app --reload --port 8001`.

The API creates its operational tables on startup. Apply `supabase/migrations/202612170001_roles_and_field_updates.sql` to a Supabase project before enabling agent accounts. Production still needs verified backups, managed secrets, abuse controls, audit logs and a tested retention/deletion process.

## Endpoints
- `GET /api/v1/status`
- `POST /api/v1/participants`
- `POST /api/v1/feedback`
- `GET /api/v1/admin/overview` (Bearer token)
- `GET /api/v1/admin/feedback` (Bearer token)
- `POST /api/v1/admin/roles` (Bearer admin token; assigns an existing Supabase Auth user)
- `GET /api/v1/auth/me` (Supabase access token)
- `POST /api/v1/field/updates` and `GET /api/v1/field/updates` (Supabase access token + assigned role)

Configure `SUPABASE_URL` and `SUPABASE_ANON_KEY` on the backend. The API validates bearer sessions with Supabase Auth `/auth/v1/user`; it does not trust role claims supplied by the browser. Role assignments are stored server-side in `user_roles`. A field agent is restricted to their assigned LGA; coordinators/reviewers/admin roles can read the wider update queue. Assign roles only to authenticated users, using their Supabase Auth UUID. The legacy `ADMIN_TOKEN` remains a server-side bootstrap control and must be a long random secret.

Never commit real secrets. Do not collect political affiliation or use participant records for political targeting.

## Meta hashtag reporting (five-minute sync)
The root render.yaml defines a Render Cron Job that runs python meta_sync.py every five minutes (UTC). Set encrypted service variables DATABASE_URL, META_PAGE_ID and META_PAGE_ACCESS_TOKEN. Never commit the token or place it in frontend code.

The synchronizer reads recent posts published by the connected Facebook Page and recent public media returned by the authorised Instagram hashtag-search endpoints. It matches the two official hashtags and extracts co-occurring hashtags from those matching captions. The public endpoint returns aggregated counts for the two official hashtags plus a ranked related-hashtag discovery list; it does not expose commenter identities or access tokens. Related tags are suggestions, not additional official march hashtags.

Scope limitation: this counts matching posts published by the connected Page only; it does not search all public Facebook posts. Meta Page Insights metrics often refresh less frequently than five minutes. Polling cadence is not a guarantee that underlying reach metrics update on every check. The Page token must have the required permissions and the Meta app must have the access level Meta requires.
