#!/usr/bin/env bash
# Configure GitHub Pages to use oyogovandheryouths.com.ng and enforce HTTPS.
# Requires: GitHub CLI (gh), an authenticated account with repository admin access,
# and DNS records already pointing to GitHub Pages.
set -Eeuo pipefail

OWNER="omode25-cell"
REPO="apm-youngs-campaign-advert.github.io"
DOMAIN="oyogovandheryouths.com.ng"
REPO_SLUG="${OWNER}/${REPO}"

command -v gh >/dev/null 2>&1 || {
  echo "ERROR: GitHub CLI (gh) is not installed." >&2
  echo "Install it from https://cli.github.com/ and rerun this script." >&2
  exit 1
}

gh auth status >/dev/null 2>&1 || {
  echo "ERROR: GitHub CLI is not authenticated." >&2
  echo "Run: gh auth login" >&2
  exit 1
}

echo "Checking repository access..."
gh repo view "${REPO_SLUG}" --json name,defaultBranchRef >/dev/null

echo "Checking DNS records (diagnostic only)..."
if command -v dig >/dev/null 2>&1; then
  echo "A records for ${DOMAIN}:"
  dig +short A "${DOMAIN}" || true
  echo "CNAME for www.${DOMAIN}:"
  dig +short CNAME "www.${DOMAIN}" || true
  echo "TXT ownership verification record:"
  dig +short TXT "_github-pages-challenge-${OWNER}.${DOMAIN}" || true
else
  echo "NOTE: dig is unavailable; skipping DNS diagnostics."
fi

echo
echo "Updating GitHub Pages custom domain and HTTPS enforcement..."
# This uses GitHub's official Pages API. It does not change DNS records.
gh api --method PATCH "repos/${REPO_SLUG}/pages" \
  -f cname="${DOMAIN}" \
  -F https_enforced=true \
  --jq '{html_url: .html_url, cname: .cname, https_enforced: .https_enforced, status: .status}'

echo
echo "Checking the saved Pages configuration..."
CONFIG="$(gh api "repos/${REPO_SLUG}/pages")"
printf '%s\n' "${CONFIG}" | gh api --method GET "repos/${REPO_SLUG}/pages" \
  --jq '"Domain: " + (.cname // "(not set)") + "\\nHTTPS enforced: " + (.https_enforced | tostring) + "\\nStatus: " + (.status // "unknown")'

echo
echo "Checking public HTTPS response..."
if command -v curl >/dev/null 2>&1; then
  curl --silent --show-error --location --max-time 20 \
    --output /dev/null --write-out 'HTTPS response: %{http_code}\nFinal URL: %{url_effective}\n' \
    "https://${DOMAIN}/" || {
      echo "WARNING: HTTPS is not reachable yet. DNS propagation or certificate issuance may still be pending." >&2
    }
fi

echo
echo "Finished. If GitHub reports that HTTPS cannot yet be enforced, wait for DNS verification"
echo "and certificate provisioning, then rerun this script. Do not disable DNSSEC or remove mail records blindly."
