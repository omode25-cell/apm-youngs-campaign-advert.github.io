# #OYOYOUTHMOB/LIZE

Oyo Youth Appreciation & Civic Participation Platform

A community-led digital platform for youth appreciation, creativity, civic learning, feedback and local participation in Oyo State.

## Website

https://omode25-cell.github.io/apm-youngs-campaign-advert.github.io/

## What is included

- `site/` — responsive website and global design system.
- `site/assets/js/i18n.js` — language selector with English, Yorùbá, Saki Yorùbá and deep Yorùbá starter translations. Dialect translations still require fluent local review.
- `site/assets/js/main.js` — navigation, registration and feedback flows.
- `backend/` — FastAPI service for participant interest and feedback submissions, PostgreSQL storage and protected organiser summary endpoints.
- `render.yaml` — Render Blueprint for the API and static site.
- `colab/` — Google Colab workbenches for repository development and publishing.
- `.github/workflows/` — GitHub Pages deployment, release validation and ZIP packaging.
- `docs/` — client delivery, backend integration, localization and deployment guidance.

## Run the frontend locally

From the repository root:

```bash
python -m http.server 8000 --directory site
```

Open http://localhost:8000.

The frontend API URL is configured in `site/assets/js/config.js`. It is intentionally blank in the repository. With no API URL, the forms clearly operate in local-demo mode and store drafts only in the current browser. They do not send submissions to the project team.

## Run the backend locally

1. Create a PostgreSQL database.
2. Copy `backend/.env.example` to `backend/.env` and fill in real values locally (never commit the file).
3. Install dependencies and run the API:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

4. Check http://127.0.0.1:8001/api/v1/status.
5. Set `window.APP_CONFIG.apiBaseUrl` in `site/assets/js/config.js` to `http://127.0.0.1:8001` for local integration testing.

API endpoints:
- `GET /api/v1/status`
- `POST /api/v1/participants`
- `POST /api/v1/feedback`
- `GET /api/v1/admin/overview` (Bearer token)
- `GET /api/v1/admin/feedback` (Bearer token)

Run backend tests:

```bash
cd backend
pytest -q
```

## Deploy

Read [the deployment runbook](docs/DEPLOYMENT_RUNBOOK.md) before deploying. GitHub Pages serves the static frontend only. The API requires a separately provisioned PostgreSQL database and Render environment variables. A blank frontend API URL is deliberate until the API is live and verified.

The GitHub Actions release workflow packages the complete repository as a downloadable ZIP artifact. The validation workflow checks Python compilation, backend tests, JavaScript syntax and required website files.

## Important production limitations

The merged code is a tested application foundation, not a fully commissioned production service. Before accepting real registrations:
- Provision PostgreSQL and configure Render secrets.
- Configure the frontend API URL and test real submissions end-to-end.
- Replace the bootstrap single-token admin access with named administrator accounts, roles and secure session management.
- Add production rate limiting, abuse monitoring, audit logs, database migrations, backups, retention/deletion workflows and security review.
- Obtain appropriate consent and publish a reviewed privacy notice.
- Supply only music and creative assets the project is authorised to use. The Wale Waves audio file has not been supplied.
- Obtain fluent Saki and deep Yorùbá review.
- Obtain written permission before claiming government/agency endorsement or using official marks.

The initiative is independent and community-led. It can recognise public service and invite civic participation, but does not claim to represent every young person or promote a candidate or party. Do not collect political affiliation or use participant data for political persuasion.


## 20,000-user cloud readiness (staging only)

The repository includes a Google Cloud Run deployment helper and a Locust API load profile for a nonpartisan community-information service. See docs/20K_CLOUD_CAPACITY_PLAN.md. The load test writes test registrations and must run only against a dedicated disposable staging database. It is not evidence of 20,000-user capacity until the test is executed and cloud metrics are reviewed.

- Deploy helper: infra/gcp/deploy-cloud-run.sh
- Load profile: qa/load/locustfile_20k.py
- Guarded load-test runner: scripts/run_20k_staging_load_test.sh
