# 20,000-user cloud capacity plan

## Scope

For a nonpartisan community, event-information, learning and civic-participation service: voluntary registration, private dashboards, feedback and ordinary user-submitted links. No automated hashtag posting, manufactured trending activity, paid views/clicks/likes or coordinated political persuasion.

## Targets (not measured results)

- 20,000 registered accounts across the event window.
- Design and test for up to 20,000 concurrent API clients.
- 48-hour operating window.
- Proposed acceptance targets: p95 API latency <= 2.5 seconds under the agreed workload, successful writes persist, no unexplained 5xx spikes, and verified backup/restore.

A Locust API run is not proof of 20,000 fully active human browser sessions. Add browser/RUM testing for frontend performance.

## Google Cloud layout

1. Cloud CDN / HTTPS frontend delivery.
2. Cloud Run API with bounded concurrency, warm minimum instances and tested maximum instance ceiling.
3. Cloud SQL PostgreSQL with production HA, automated backups and point-in-time recovery.
4. Secret Manager for database URL and organiser credentials.
5. Cloud Monitoring alerts for request count, latency, 4xx/5xx, instance count, CPU, memory, DB connections and storage.
6. Cloud Tasks / Pub/Sub for non-blocking background work.

The deployment script deploys the API only. Cloud SQL, secrets, IAM, billing, quotas and connectivity must already be provisioned. It does not create a production database automatically.

## Production gates

- Replace the shared admin bearer token with named organiser identities, RBAC and auditable sessions.
- Add database connection pooling / managed pooler and verify Cloud SQL connection limits.
- Add rate limiting, bot protection, request IDs and abuse monitoring.
- Add idempotency for retry-safe registration.
- Verify privacy notice, retention/deletion and access controls.
- Configure exact CORS origins and Secret Manager IAM; never put secrets in frontend config or Git.
- Test restore and incident response.

## Staging load test

The Locust profile sends status checks and real registration writes. It can create 20,000 test records. Run only against a dedicated disposable staging database after setting CONFIRM_DISPOSABLE_STAGING_DATABASE=YES. Never target production or the public GitHub Pages site.

Install Locust from qa/load/requirements-load.txt, set STAGING_API_BASE_URL to a dedicated HTTPS staging API, set the confirmation variable to YES, then run scripts/run_20k_staging_load_test.sh with USERS=20000, SPAWN_RATE=250 and RUN_TIME=10m.

Review the HTML/CSV report and cloud metrics. Approve the run with the database owner because it creates data and consumes billable resources. Repeat with realistic ramp profiles and read/write ratios.

## Deployment

See infra/gcp/deploy-cloud-run.sh. Deploy to staging, verify /api/v1/status and /api/v1/health/ready, run staged load tests, then promote only after security, privacy, performance and recovery gates pass.
