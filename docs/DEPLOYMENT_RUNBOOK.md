# Deployment runbook

## 1. GitHub Pages

The repository's Pages workflow deploys the `site/` directory. Confirm the repository Pages setting uses GitHub Actions and check the Actions tab for a successful deploy.

Website URL:
`https://omode25-cell.github.io/apm-youngs-campaign-advert.github.io/`

## 2. Provision the database

Create a managed PostgreSQL database in Render. Copy its private/internal connection URL for use by the API service. Do not put it in GitHub, notebooks, frontend JavaScript or this document.

## 3. Deploy the Render Blueprint

Use the repository's `render.yaml` Blueprint. It defines:
- `oyo-youth-appreciation-api` — Python/FastAPI web service, rooted at `backend/`.
- `ibadan-anthem-youth-hub` — static website published from `site/`.

When Render prompts for environment variables, set:
- `DATABASE_URL` — the managed PostgreSQL connection URL.
- `ADMIN_TOKEN` — a long, random secret generated for the API's bootstrap admin endpoints.
- `APP_ALLOWED_ORIGINS` — the exact public website origin(s), comma-separated.

Do not use the sample values in `backend/.env.example` as real credentials.

## 4. Connect the frontend

After the API is deployed and its health endpoint responds successfully, edit `site/assets/js/config.js`:

```js
window.APP_CONFIG = Object.freeze({
  apiBaseUrl: "https://YOUR-API-SERVICE.onrender.com"
});
```

Commit and push this public URL configuration. It is not a secret. Never place the database URL or admin token in this file.

## 5. Verify the integration

1. Open `https://YOUR-API-SERVICE.onrender.com/api/v1/status`.
2. Confirm the response reports `status: ok` and `database_configured: true`.
3. Submit a test participant entry with explicit consent.
4. Submit a test feedback entry with explicit consent.
5. Verify the records were saved in PostgreSQL.
6. Verify the protected organiser endpoints reject requests without the bearer token.
7. Delete test data before opening public registration.

## 6. Before public launch

The current admin endpoints use one shared bearer token and are only a bootstrap mechanism. They are not a substitute for named admin accounts, multi-factor authentication, role-based permissions, secure sessions and audit trails. Add those controls before exposing organiser tools to a team.

Also complete:
- privacy notice and data retention/deletion process;
- rate limiting, spam controls and abuse monitoring;
- database backups and restore test;
- migrations and deployment rollback plan;
- accessibility, mobile and cross-browser testing;
- fluent local-language review;
- authorised music, images, logos and event permissions;
- live end-to-end test and incident contact.

The API has a small automated test suite. Those tests use a fake database connection; they validate endpoint behaviour, not a live Render/PostgreSQL deployment.
