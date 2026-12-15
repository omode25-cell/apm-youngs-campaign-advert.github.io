#!/usr/bin/env bash
set -Eeuo pipefail
: "${GCP_PROJECT_ID:?Set GCP_PROJECT_ID}"
: "${GCP_REGION:=africa-south1}"
: "${CLOUD_RUN_SERVICE:=oyo-youth-api}"
: "${CLOUD_SQL_INSTANCE:?Set CLOUD_SQL_INSTANCE (project:region:instance)}"
: "${DATABASE_URL_SECRET:=oyo-youth-database-url}"
: "${ADMIN_TOKEN_SECRET:=oyo-youth-admin-token}"
: "${APP_ALLOWED_ORIGINS:?Set exact deployed frontend origins}"
: "${MAX_INSTANCES:=100}"
: "${MIN_INSTANCES:=2}"
: "${CONCURRENCY:=80}"
: "${DB_POOL_MIN_SIZE:=1}"
: "${DB_POOL_MAX_SIZE:=5}"
: "${DB_POOL_TIMEOUT:=5}"
: "${DB_CONNECT_TIMEOUT:=5}"
DB_CONNECTION_BUDGET=$((MAX_INSTANCES * DB_POOL_MAX_SIZE))
echo "Configured theoretical API->DB connection ceiling: ${DB_CONNECTION_BUDGET}"
echo "Verify Cloud SQL/PgBouncer capacity plus admin and maintenance headroom."
command -v gcloud >/dev/null || { echo "Install gcloud CLI." >&2; exit 1; }
gcloud config set project "$GCP_PROJECT_ID" >/dev/null
gcloud services enable run.googleapis.com cloudbuild.googleapis.com sqladmin.googleapis.com secretmanager.googleapis.com --project "$GCP_PROJECT_ID"
for secret in "$DATABASE_URL_SECRET" "$ADMIN_TOKEN_SECRET"; do
  gcloud secrets describe "$secret" --project "$GCP_PROJECT_ID" >/dev/null 2>&1 || { echo "Missing Secret Manager secret: $secret" >&2; exit 1; }
  gcloud secrets versions list "$secret" --project "$GCP_PROJECT_ID" --filter="state=ENABLED" --format="value(name)" | grep -q . || { echo "Secret $secret has no enabled version." >&2; exit 1; }
done
gcloud run deploy "$CLOUD_RUN_SERVICE" --source backend --region "$GCP_REGION" --platform managed --allow-unauthenticated \
  --port 8080 --cpu 2 --memory 2Gi --concurrency "$CONCURRENCY" \
  --min "$MIN_INSTANCES" --max "$MAX_INSTANCES" --add-cloudsql-instances "$CLOUD_SQL_INSTANCE" \
  --set-secrets "DATABASE_URL=${DATABASE_URL_SECRET}:latest,ADMIN_TOKEN=${ADMIN_TOKEN_SECRET}:latest" \
  --set-env-vars "APP_ALLOWED_ORIGINS=${APP_ALLOWED_ORIGINS},DB_POOL_MIN_SIZE=${DB_POOL_MIN_SIZE},DB_POOL_MAX_SIZE=${DB_POOL_MAX_SIZE},DB_POOL_TIMEOUT=${DB_POOL_TIMEOUT},DB_CONNECT_TIMEOUT=${DB_CONNECT_TIMEOUT}" \
  --project "$GCP_PROJECT_ID"
echo "Deployment completed. Verify /api/v1/status, /api/v1/health/live and /api/v1/health/ready."
echo "This does not prove 20,000-user capacity; run staged load and endurance tests first."
