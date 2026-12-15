#!/usr/bin/env bash
set -Eeuo pipefail
: "${STAGING_API_BASE_URL:?Set dedicated HTTPS staging API URL}"
: "${CONFIRM_DISPOSABLE_STAGING_DATABASE:?Set to YES only for disposable staging DB}"
: "${USERS:=20000}"
: "${SPAWN_RATE:=250}"
: "${RUN_TIME:=10m}"
[[ "$CONFIRM_DISPOSABLE_STAGING_DATABASE" == "YES" ]] || { echo "Refusing: disposable DB confirmation required." >&2; exit 2; }
[[ "$STAGING_API_BASE_URL" == https://* ]] || { echo "Refusing non-HTTPS URL." >&2; exit 2; }
[[ "$STAGING_API_BASE_URL" != *"omode25-cell.github.io"* ]] || { echo "Refusing public Pages site." >&2; exit 2; }
command -v locust >/dev/null || { echo "Install Locust using qa/load/requirements-load.txt"; exit 1; }
export LOAD_TEST_RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p reports
locust -f qa/load/locustfile_20k.py --headless --host "$STAGING_API_BASE_URL" --users "$USERS" --spawn-rate "$SPAWN_RATE" --run-time "$RUN_TIME" --stop-timeout 30 --csv "reports/20k-$LOAD_TEST_RUN_ID" --html "reports/20k-$LOAD_TEST_RUN_ID.html"
echo "Review failures, p95/p99 latency, Cloud Run instance count, CPU/memory, Cloud SQL connections and write latency."
echo "Remove staging test rows before reusing the database."
