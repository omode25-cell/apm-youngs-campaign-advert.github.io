# Staged UX and 1,000-leader cohort test plan

## Purpose and guardrails

This is a nonpartisan product usability and reliability study. All 1,000 cohort members are synthetic profiles, not real youth leaders, respondents, endorsements or testimonials. Do not add party affiliation, voting preference, religion, ethnicity, phone numbers or other sensitive attributes. Never run the load test against production.

## Stage 1 — Browser UI and accessibility

The Selenium suite runs real Chrome/Chromium sessions against the static application. It checks the appreciation landing page, gratitude-walk anchors, navigation targets, all four language selector choices, language persistence, consent, registration, feedback, browser errors and responsive widths of 320, 360, 375, 390, 425, 768, 1024, 1280 and 1440 CSS pixels. It also tests mobile-menu Escape-key behaviour and focus restoration.

A successful test run uploads desktop and mobile screenshots as the oyo-chromium-selenium-evidence artifact.

## Stage 2 — Representative user journeys

The cohort is distributed across Oyo State's 33 LGAs and six participation interests. Planned scenarios include mobile-first participants, desktop coordinators, English and Yorùbá selection, Saki and deep Yorùbá starter-copy review, valid and invalid registration, feedback with and without consent, and participants who need clear privacy and confirmation messages.

These profiles test product usability only. They are not political segments and are not used to persuade or profile real people.

## Stage 3 — API and data-integrity load

The manual 1,000-person workflow sends 1,000 synthetic registration requests and 1,000 synthetic feedback requests to a disposable staging API, with up to 100 concurrent workers. It first requires the backend database readiness endpoint to return HTTP 200 and status ready.

Gate criteria:
- 2,000 successful HTTP 201 responses;
- zero failed requests;
- p95 request latency no greater than 2.5 seconds;
- no production endpoint or production database;
- a report containing synthetic batch identifiers and timings only.

The script writes unique batch markers into synthetic email and message fields and prints SQL to remove only that batch. Review the SQL and run it against the disposable staging database after the test. Do not run cleanup against production.

## Stage 4 — Human review

Automated browser tests cannot approve language quality, visual hierarchy, event logistics, privacy wording or official endorsement claims. Obtain fluent Saki-area Yorùbá and deep Yorùbá reviews, keyboard and screen-reader review, confirmation that event dates/locations/partners/government marks/public claims are authorised, and permission for any audio recording.

## Stage 5 — Release decision

Production is NO-GO if a critical/high defect remains, Selenium fails, staging database readiness fails, the 1,000-person gate fails, the frontend points to a demo or incorrect API, or organiser access is not adequately secured.

The current backend uses one shared organiser bearer token. Before handling participant information at scale, replace it with named accounts, role-based permissions, secure session/token lifecycle, audit logs and recovery procedures. Confirm backups, retention/deletion, rate limiting and incident response.

## Run locally

Install Chrome/Chromium, then run:
- pip install selenium pytest
- python -m http.server 8765 --directory site
- pytest -q qa/selenium/test_user_journeys.py

For the load test, set STAGING_API_BASE_URL, CONFIRM_DISPOSABLE_STAGING_DATABASE=YES, and optionally COHORT_SIZE=1000 and COHORT_CONCURRENCY=100. Then run:
- python qa/load/simulate_1000_youth_leaders.py

The GitHub workflow runs Selenium automatically on pull requests and pushes to main. The 1,000-person test is a separate manual workflow option and is blocked until the staging environment has been explicitly confirmed as disposable.
