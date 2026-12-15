#!/usr/bin/env python3
"""Verify public site and live API readiness without writing production records."""
import os
import sys
import time
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

site = os.environ.get("LIVE_SITE_URL", "").strip()
api = os.environ.get("LIVE_API_BASE_URL", "").strip().rstrip("/")
render_site = os.environ.get("LIVE_RENDER_SITE_URL", "").strip()
if not site or not api or not render_site:
    raise SystemExit("LIVE_SITE_URL, LIVE_RENDER_SITE_URL and LIVE_API_BASE_URL must be configured as GitHub production environment secrets.")

config_path = Path("site/assets/js/config.js")
if not config_path.is_file():
    raise SystemExit("Public frontend config file is missing.")
config_text = config_path.read_text(encoding="utf-8")
match = re.search(r"""apiBaseUrl\\s*:\\s*["']([^"']*)["']""", config_text)
if not match or match.group(1).rstrip("/") != api:
    raise SystemExit("site/assets/js/config.js apiBaseUrl must exactly match LIVE_API_BASE_URL before production release.")

def get(url):
    request = Request(url, headers={"User-Agent": "oyo-youth-release-gate/1.0"})
    with urlopen(request, timeout=15) as response:
        return response.status, response.read(300_000).decode("utf-8", "replace")

last_error = None
for attempt in range(1, 25):
    try:
        site_status, site_body = get(site)
        render_site_status, render_site_body = get(render_site)
        api_status, api_body = get(api + "/api/v1/health/ready")
        if site_status == 200 and render_site_status == 200 and api_status == 200 and '"status":"ready"' in api_body.replace(" ", ""):
            print("GitHub Pages and Render static site both returned HTTP 200.")
            print("API database and organiser configuration readiness returned HTTP 200.")
            break
        last_error = f"Unexpected HTTP status: GitHub Pages={site_status}, Render static site={render_site_status}, API={api_status}; readiness response was not ready."
    except (URLError, HTTPError, TimeoutError) as exc:
        last_error = str(exc)
    if attempt < 24:
        time.sleep(10)
else:
    raise SystemExit("Live smoke test failed: " + str(last_error))

# Verify unauthenticated organiser access is rejected; do not read or expose organiser data.
try:
    get(api + "/api/v1/admin/overview")
except HTTPError as exc:
    if exc.code != 401:
        raise SystemExit(f"Organiser endpoint returned {exc.code} without credentials; expected 401.")
else:
    raise SystemExit("Organiser endpoint did not reject an unauthenticated request.")
print("Organiser endpoint correctly rejects unauthenticated access.")

# Verify that browser requests from both published frontends are allowed by the API CORS policy.
for frontend in (site, render_site):
    origin = urlsplit(frontend)
    origin_value = f"{origin.scheme}://{origin.netloc}"
    request = Request(
        api + "/api/v1/participants",
        data=b"",
        method="OPTIONS",
        headers={
            "Origin": origin_value,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
            "User-Agent": "oyo-youth-release-gate/1.0",
        },
    )
    with urlopen(request, timeout=15) as response:
        allowed = response.headers.get("Access-Control-Allow-Origin")
        if response.status not in (200, 204) or allowed != origin_value:
            raise SystemExit(f"CORS preflight failed for published origin: {origin_value}")
print("CORS preflight passed for both published frontends.")
