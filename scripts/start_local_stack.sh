#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
command -v docker >/dev/null 2>&1 || { echo "Docker is required. Install Docker Desktop or Docker Engine with Compose v2." >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "Docker Compose v2 is required." >&2; exit 1; }
if [[ ! -f .env ]]; then
  cat > .env <<'ENV'
LOCAL_DB_PASSWORD=local-only-change-me
LOCAL_ADMIN_TOKEN=replace-this-with-a-long-random-local-token
ENV
  echo "Created root .env. Replace LOCAL_ADMIN_TOKEN before using organiser endpoints."
fi
docker compose --env-file .env -f docker-compose.local.yml up --build -d
echo "API: http://127.0.0.1:8001/api/v1/status"
echo "Readiness: http://127.0.0.1:8001/api/v1/health/ready"
echo "API docs: http://127.0.0.1:8001/docs"
echo "Website: python -m http.server 8000 --directory site"
