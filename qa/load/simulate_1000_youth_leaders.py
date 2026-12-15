#!/usr/bin/env python3
"""Synthetic 1,000-person civic-platform API cohort. Run against disposable staging only."""
import concurrent.futures
import json
import os
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = os.environ.get("STAGING_API_BASE_URL", "").rstrip("/")
COHORT = int(os.environ.get("COHORT_SIZE", "1000"))
CONCURRENCY = int(os.environ.get("COHORT_CONCURRENCY", "100"))
CONFIRM = os.environ.get("CONFIRM_DISPOSABLE_STAGING_DATABASE", "")
BATCH = os.environ.get("COHORT_BATCH_ID", "qa-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"))
LGAS = [
    "Afijio", "Akinyele", "Atiba", "Atisbo", "Egbeda", "Ibadan North",
    "Ibadan North-East", "Ibadan North-West", "Ibadan South-East",
    "Ibadan South-West", "Ibarapa Central", "Ibarapa East", "Ibarapa North",
    "Ido", "Irepo", "Iseyin", "Itesiwaju", "Iwajowa", "Kajola", "Lagelu",
    "Ogbomoso North", "Ogbomoso South", "Ogo Oluwa", "Olorunsogo",
    "Oluyole", "Ona Ara", "Orelope", "Ori Ire", "Oyo East", "Oyo West",
    "Saki East", "Saki West", "Surulere",
]
INTERESTS = [
    "Music, film and creative arts", "Digital skills and innovation",
    "Join or start a community group", "Public discussion and civic learning",
    "Volunteering and local projects", "Events and partnerships",
]


def request_json(path, payload=None, timeout=20):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        API + path, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "oyo-youth-qa-cohort/1.0"},
        method="GET" if payload is None else "POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, time.perf_counter() - start, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        return error.code, time.perf_counter() - start, {"error": error.read().decode(errors="replace")}
    except Exception as error:
        return 0, time.perf_counter() - start, {"error": str(error)}


def leader_journey(index):
    marker = f"QA_LOAD_TEST:{BATCH}:{index:04d}"
    registration = request_json("/api/v1/participants", {
        "name": f"Synthetic Youth Leader {index:04d}",
        "email": f"qa-loadtest+{BATCH}-{index:04d}@example.test",
        "lga": LGAS[(index - 1) % len(LGAS)],
        "interest": INTERESTS[(index - 1) % len(INTERESTS)],
        "message": marker + " — synthetic QA profile, not a real person.",
        "consent": True,
        "privacy_notice_version": "qa-load-test",
    })
    feedback = request_json("/api/v1/feedback", {
        "message": marker + " — synthetic feedback: improve event information and accessibility.",
        "category": "qa-load-test",
        "consent": True,
    })
    return {"leader": index, "registration": registration, "feedback": feedback}


def main():
    if not API.startswith("https://"):
        raise SystemExit("STAGING_API_BASE_URL must be an HTTPS staging API URL.")
    if CONFIRM != "YES":
        raise SystemExit("Set CONFIRM_DISPOSABLE_STAGING_DATABASE=YES only after confirming this is a disposable staging database.")
    if "staging" not in API.lower() and os.environ.get("ALLOW_NONSTAGING_HOST") != "YES":
        raise SystemExit("Hostname must identify staging. For an isolated QA hostname, set ALLOW_NONSTAGING_HOST=YES after review.")
    if not 1 <= COHORT <= 1000 or not 1 <= CONCURRENCY <= 1000:
        raise SystemExit("COHORT_SIZE and COHORT_CONCURRENCY must be between 1 and 1000.")
    status, _, health = request_json("/api/v1/health/ready", timeout=10)
    if status != 200 or health.get("status") != "ready":
        raise SystemExit(f"Staging readiness failed: HTTP {status} {health}")

    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        journeys = list(pool.map(leader_journey, range(1, COHORT + 1)))
    elapsed = time.perf_counter() - started
    latencies, failures = [], []
    for journey in journeys:
        for step in ("registration", "feedback"):
            code, duration, body = journey[step]
            latencies.append(duration)
            if code != 201 or not body.get("accepted"):
                failures.append({"leader": journey["leader"], "step": step, "status": code, "body": body})
    ordered = sorted(latencies)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * .95))] if ordered else 0
    report = {
        "batch_id": BATCH, "cohort_size": COHORT, "concurrency": CONCURRENCY,
        "journeys_completed": sum(
            not any(f["leader"] == item["leader"] for f in failures) for item in journeys
        ),
        "requests": COHORT * 2, "failed_requests": len(failures),
        "elapsed_seconds": round(elapsed, 2),
        "requests_per_second": round(len(latencies) / elapsed, 2),
        "p95_request_seconds": round(p95, 3), "failures_sample": failures[:25],
        "synthetic_only": True, "target": API,
    }
    Path("qa-artifacts").mkdir(exist_ok=True)
    Path("qa-artifacts/1000-leader-cohort.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("\nCLEANUP SQL (review and run only on the disposable staging DB):")
    print(f"DELETE FROM participants WHERE email LIKE 'qa-loadtest+{BATCH}-%@example.test';")
    print(f"DELETE FROM feedback WHERE message LIKE 'QA_LOAD_TEST:{BATCH}:%';")
    if failures or p95 > 2.5:
        raise SystemExit("COHORT GATE FAILED: resolve errors or p95 latency above 2.5 seconds.")
    print("COHORT GATE PASSED.")


if __name__ == "__main__":
    main()
