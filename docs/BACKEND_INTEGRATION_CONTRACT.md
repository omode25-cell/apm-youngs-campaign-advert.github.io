# Backend integration contract (implementation specification)

## Current state
The static GitHub Pages frontend cannot itself provide secure server-side storage. Until an API is deployed and configured, forms must continue to identify themselves as local prototypes. Do not silently imply that a submission reached an organiser.

## Proposed API
Configure the frontend with a deployment-time API base URL (for example, `window.APP_CONFIG.apiBaseUrl`) rather than hard-coding secrets or service credentials into browser JavaScript.

### Public endpoints
- `POST /api/v1/participants` — create a participant record after consent.
- `POST /api/v1/feedback` — submit a suggestion or experience report.
- `POST /api/v1/stories` — submit a story or creative contribution for moderation.
- `GET /api/v1/programmes` — list published programmes and events.
- `GET /api/v1/knowledge/questions` — retrieve approved civic-learning questions.
- `GET /api/v1/status` — health check with no sensitive information.

### Organiser endpoints (authenticated)
- `GET /api/v1/admin/overview` — aggregate counts and trends.
- `GET /api/v1/admin/participants` — paginated, access-controlled participant records.
- `PATCH /api/v1/admin/submissions/:id` — moderation status and internal notes.
- `GET /api/v1/admin/audit-log` — privileged activity history.

## Data principles
- Collect only fields required to administer the initiative.
- Keep contact details private; public analytics are aggregate and de-identified.
- Political opinions and party affiliation are not required fields and must not be inferred.
- Use explicit consent, retention periods, correction/deletion workflows and least-privilege roles.
- Validate every field on the server; apply rate limits, CSRF protections where applicable, spam controls and secure session handling.
- Store credentials only in the backend host's secret manager. Never put database passwords, API tokens or private keys in GitHub Pages assets.

## Participant payload example
```json
{
  "name": "Participant name",
  "email": "participant@example.org",
  "lga": "Ibadan North",
  "interest": "Community volunteering",
  "message": "Optional message",
  "consent": true,
  "privacy_notice_version": "2026-12-15"
}
```

The example is illustrative. Production API schemas, validation rules, database migrations, authentication and deployment health checks must be implemented and tested before the UI is switched from prototype mode.

## Connect the static frontend
Edit `site/assets/js/config.js` and set `apiBaseUrl` to the deployed API origin, for example `https://your-api-service.onrender.com`. This value is public configuration, not a secret. Never place `DATABASE_URL` or `ADMIN_TOKEN` in this file.

With an empty API URL, the interest form and feedback form clearly remain local prototypes. With a configured API URL, they submit to the API endpoints described above.
