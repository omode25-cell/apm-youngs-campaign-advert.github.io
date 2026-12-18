# Supabase setup — Ibadan Anthem

Supabase is the PostgreSQL database and authentication provider for this application. Render is only the optional host for the FastAPI service and five-minute Meta cron worker; do not create a separate Render PostgreSQL database.

## 1. Create or select the Supabase project

1. Open https://supabase.com/dashboard and create/select the production project.
2. In **SQL Editor**, run the complete migration at `supabase/migrations/202612180001_initial_app_schema.sql`.
3. Open **Project Settings → Database → Connect** and copy the **Session pooler** connection string. Keep its password private.
4. Open **Project Settings → API** and copy the Project URL and publishable/anon key for Supabase Auth.

## 2. Configure the API and scheduled worker

In the Render Blueprint services `oyo-youth-appreciation-api` and `oyo-youth-meta-sync`, configure these encrypted environment variables:

- `SUPABASE_DB_URL`: Supabase Session Pooler connection string (server-side secret).
- API service only: `SUPABASE_URL`: Supabase Project URL.
- API service only: `SUPABASE_ANON_KEY`: Supabase publishable/anon key used to validate user sessions.
- API service only: `ADMIN_TOKEN`: long random secret.
- Meta worker only: `META_PAGE_ID`, `META_PAGE_ACCESS_TOKEN`; optionally `META_IG_USER_ID`.
- Both services: required Meta/API configuration as listed in `backend/.env.example`.

Never put the database password, service-role key, Page access token, or admin token in website JavaScript, public GitHub files, or chat messages. Do not use the Supabase service-role key in the browser.

## 3. Configure the website API address

After the FastAPI service has been deployed, set `apiBaseUrl` in `site/assets/js/config.js` to its HTTPS base URL (no trailing slash), then publish the Pages site. The homepage requests `/api/v1/public/meta/hashtags` and refreshes its display every five minutes.

## 4. Verify

- `GET /api/v1/health/live` should return `{"status":"alive"}`.
- `GET /api/v1/status` should report `database_configured: true` and Supabase auth configured.
- `GET /api/v1/public/meta/hashtags` should initially report `pending`; after a successful worker run it should return the latest snapshot.
- Confirm the cron worker succeeds at its five-minute schedule. A five-minute polling interval does not guarantee Meta refreshes its underlying hashtag results every five minutes.

## Data coverage

Facebook data is limited to recent posts on the connected Page. Instagram data is limited to recent public media returned by Meta's authorised hashtag-search API for the connected professional account. These figures are not platform-wide totals or a complete census of every public post.
