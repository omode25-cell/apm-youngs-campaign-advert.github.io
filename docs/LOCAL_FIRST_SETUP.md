# Local-first setup (no Google Cloud account required)

Develop and functionally test the application before creating a Google Cloud project. This stack uses Docker Compose, local PostgreSQL and the existing FastAPI backend. It creates no cloud resources and incurs no Google Cloud charges.

## Requirements
- Git
- Docker Desktop (Windows/macOS) or Docker Engine with Docker Compose v2
- Python 3.10+ to serve the static website

## Start the API and database
From the repository root:

```bash
bash scripts/start_local_stack.sh
```

The script creates a root `.env` with local-only placeholders on first run. Replace `LOCAL_ADMIN_TOKEN` with a long random value before using organiser endpoints. Never reuse local credentials in a hosted environment.

Check:
- API status: http://127.0.0.1:8001/api/v1/status
- API readiness: http://127.0.0.1:8001/api/v1/health/ready
- Interactive API docs: http://127.0.0.1:8001/docs

PostgreSQL data persists in the named Docker volume `oyo_local_postgres`. Stop containers but keep data with:

```bash
docker compose --env-file .env -f docker-compose.local.yml down
```

Erase the local database and all local test records only when intended:

```bash
docker compose --env-file .env -f docker-compose.local.yml down -v
```

## Connect the website to the local API
Edit `site/assets/js/config.js`:

```js
window.APP_CONFIG = Object.freeze({
  apiBaseUrl: "http://127.0.0.1:8001"
});
```

In another terminal, from the repository root:

```bash
python -m http.server 8000 --directory site
```

Open http://127.0.0.1:8000. Registration and feedback will then be sent to the local API and local PostgreSQL database. If `apiBaseUrl` remains blank, the website stays in browser-local demo mode and does not send submissions to the API.

## Run backend tests without cloud services

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Start the Compose stack first for database-backed integration tests.

## Later: activate cloud deployment
When a Google Cloud project is available, provision a staging project, enable billing, create Cloud SQL and Secret Manager resources, configure IAM and quotas, then deploy the existing API. Set the public frontend API URL only after the hosted API passes readiness and end-to-end checks.

Local testing does not establish public availability, production security, high availability or 20,000-concurrent-user capacity. That target must be measured against a dedicated staging service and disposable database.
