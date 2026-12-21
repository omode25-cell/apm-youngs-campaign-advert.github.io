# Deployment runbook

## Current deployment targets
- Public website: GitHub Pages at https://omode25-cell.github.io/apm-youngs-campaign-advert.github.io/
- API: Google Cloud Run (one-click workflow).
- Database/authentication: Supabase PostgreSQL + Supabase Auth.
- File storage: Supabase Storage.
- Secrets: Google Secret Manager.

## One-click Google Cloud deployment
Follow [ONE_CLICK_GOOGLE_CLOUD_DEPLOYMENT.md](ONE_CLICK_GOOGLE_CLOUD_DEPLOYMENT.md). Complete the one-time Workload Identity Federation, service-account and Secret Manager configuration. Then open the Cloud Deployment Centre at `/cloud-deploy/` and launch the protected GitHub Actions workflow.

The workflow builds and deploys `backend/` to Cloud Run and checks `/api/v1/health/live`. Confirm `/api/v1/health/ready` and `/api/v1/status` after deployment. It does not create Supabase resources or execute database migrations.

## Connect the frontend
After the API is deployed and verified, configure `site/assets/js/config.js` with the public Cloud Run API URL:
```js
window.APP_CONFIG = Object.freeze({
  apiBaseUrl: "https://YOUR-CLOUD-RUN-SERVICE-URL"
});
```
This is a public endpoint, not a secret. Never place database URLs, admin tokens, service-role keys or Meta access tokens in frontend code.

## Supabase
1. Configure Supabase project URL, publishable/anon key and SSL-enabled PostgreSQL connection string in Google Secret Manager.
2. Apply reviewed SQL migrations from `supabase/migrations/` to the correct Supabase project.
3. Configure Auth redirect URLs and Storage bucket policies.
4. Test registration, feedback, authentication, role assignment and field updates against a staging project before production use.

## Security and operations gates
- Use Workload Identity Federation; do not store long-lived service-account JSON keys.
- Give the Cloud Run runtime identity access only to the required Secret Manager secrets.
- Replace the bootstrap admin token with named admin accounts, MFA, RBAC and audit trails before broad staff use.
- Configure rate limiting, spam controls, backups, restore testing, data retention/deletion and monitoring.
- Configure Meta and payment integrations separately, with their own approvals and server-side secrets.
- Cloud Run revision rollback does not reverse database schema changes. Keep migrations backward-compatible and restore from tested backups when needed.
- Do not claim 20,000-user capacity until staging load, endurance, browser and database tests pass.
