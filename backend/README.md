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
