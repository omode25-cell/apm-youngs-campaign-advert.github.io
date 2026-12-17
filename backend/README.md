# API service

FastAPI service for the Oyo Youth Appreciation & Civic Participation platform.

## Run locally
1. Create a PostgreSQL database.
2. Copy `.env.example` to `.env` and set `DATABASE_URL`, `ADMIN_TOKEN` and `APP_ALLOWED_ORIGINS`.
3. Install `requirements.txt`.
4. Run `uvicorn main:app --reload --port 8001`.

The API creates its two initial tables on startup. This is a starter service; production still needs database migrations, backups, a managed secret store, stronger abuse controls, admin user accounts/roles, audit logs and a tested retention/deletion process.

## Endpoints
- `GET /api/v1/status`
- `POST /api/v1/participants`
- `POST /api/v1/feedback`
- `GET /api/v1/admin/overview` (Bearer token)
- `GET /api/v1/admin/feedback` (Bearer token)

Never commit real secrets. Do not collect political affiliation or use participant records for political targeting.

## Meta hashtag reporting (five-minute sync)
The root render.yaml defines a Render Cron Job that runs python meta_sync.py every five minutes (UTC). Set encrypted service variables DATABASE_URL, META_PAGE_ID and META_PAGE_ACCESS_TOKEN. Never commit the token or place it in frontend code.

The synchronizer reads posts published by the connected Facebook Page, matches the two official hashtags, and stores aggregated post/reaction/comment/share totals. Public read-only endpoint: GET /api/v1/public/meta/hashtags. It does not expose commenter identities or access tokens.

Scope limitation: this counts matching posts published by the connected Page only; it does not search all public Facebook posts. Meta Page Insights metrics often refresh less frequently than five minutes. Polling cadence is not a guarantee that underlying reach metrics update on every check. The Page token must have the required permissions and the Meta app must have the access level Meta requires.
