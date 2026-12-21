# One-click Google Cloud deployment

## Architecture being deployed
- Public website: GitHub Pages (unchanged).
- API: Google Cloud Run, built from `backend/`.
- Database and authentication: Supabase PostgreSQL + Supabase Auth.
- Secrets: Google Secret Manager.
- Background cache/queue: Redis/Valkey is a separate optional service and is not provisioned by this API deployment workflow.
- File storage: Supabase Storage remains configured in Supabase; this workflow does not create buckets or alter bucket policies.

## One-time setup

### A. Google Cloud
1. Select/create a Google Cloud project and enable billing.
2. Enable Cloud Run, Cloud Build, Artifact Registry and Secret Manager APIs.
3. Create a dedicated deployment service account for GitHub Actions. Grant only the required Cloud Run, Cloud Build/Artifact Registry and service-account impersonation permissions.
4. Configure Workload Identity Federation with an OIDC provider restricted to this repository and the `main` branch. Do not create or store a long-lived service-account JSON key.
5. Create a separate Cloud Run runtime service account. Grant it `roles/secretmanager.secretAccessor` only on the four required secrets.

### B. Supabase and Secret Manager
Create these Secret Manager secrets and add an enabled version to each:
- `SUPABASE_DB_URL`: Supabase PostgreSQL connection string (use SSL; use a pooler-compatible connection for serverless workloads).
- `SUPABASE_URL`: Supabase project URL.
- `SUPABASE_ANON_KEY`: Supabase publishable/anon key.
- `IBADAN_ANTHEM_ADMIN_TOKEN`: long random bootstrap admin token.

Never put the service-role key in the frontend. This API currently validates user sessions through Supabase Auth and uses the database connection for application records.

### C. GitHub Actions configuration
In repository Settings -> Secrets and variables -> Actions -> Variables, create:
- `GCP_PROJECT_ID`: Google Cloud project ID.
- `GCP_WORKLOAD_IDENTITY_PROVIDER`: full Workload Identity Provider resource name.
- `GCP_DEPLOY_SERVICE_ACCOUNT`: deployment service-account email.
- `GCP_RUNTIME_SERVICE_ACCOUNT`: Cloud Run runtime service-account email.
- `APP_ALLOWED_ORIGINS`: comma-separated exact website origins, e.g. `https://omode25-cell.github.io,https://omode25-cell.github.io`.
- Optional `CLOUD_RUN_MIN_INSTANCES` (default 0) and `CLOUD_RUN_MAX_INSTANCES` (default 20).

Do not add secrets as ordinary variables. Cloud credentials and application secrets stay in Secret Manager.

## Deploy
1. Open the Cloud Deployment Centre at `/cloud-deploy/` or repository Actions.
2. Select **Deploy Ibadan Anthem API to Google Cloud Run**.
3. Press **Run workflow** on `main`; select region (default `africa-south1`) and service name (default `ibadan-anthem-api`).
4. The workflow authenticates using Workload Identity Federation, checks the required Secret Manager entries, builds and deploys the backend, then checks `/api/v1/health/live`.
5. Confirm `/api/v1/health/ready` and `/api/v1/status` manually. Readiness requires valid Supabase configuration and a working database connection.

## Scope and safety limits
- The workflow deploys the API only; it does not create a Supabase project, database, storage bucket, Redis/Valkey instance, Meta app, payment-provider account or cloud billing account.
- It does not run destructive database migrations. Apply reviewed Supabase migrations before enabling the related features.
- The bootstrap admin token remains a legacy control; replace it with named administrator accounts, RBAC, MFA and audited sessions before broad staff use.
- Cloud Run is internet reachable for the public API. Sensitive routes must enforce application authentication and authorization.
- A successful rollout is not a load-test result. Do not claim 20,000 concurrent users until staged load, database connection, monitoring and restore tests pass.
- Rollback: in Google Cloud Console -> Cloud Run -> service -> Revisions, route traffic back to the last known-good revision. Keep database changes backward-compatible; Cloud Run revision rollback cannot reverse schema changes.

## Deployment workflow
`.github/workflows/deploy-google-cloud.yml`

## Frontend deployment centre
`site/cloud-deploy/index.html` links to the protected workflow. GitHub sign-in and a manual Run workflow approval remain required by design.
