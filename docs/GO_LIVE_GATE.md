# Comprehensive go-live gate

This workflow is the release control for the Oyo Youth Appreciation application. It separates routine CI from an intentional production release.

## What the quality gate checks

1. Python compilation and FastAPI automated tests.
2. JavaScript syntax for the main application, language selector and public configuration.
3. Required site/backend files, semantic HTML landmarks, page title/default language, duplicate IDs, required user journeys, local links/assets, responsive CSS, keyboard focus support and all four language starter options.
4. Bandit backend security lint and Python dependency vulnerability audit.
5. ZIP integrity, required release files and exclusion of environment/secret files.

A successful CI run means the repository passed automated checks. It does **not** by itself certify that human-reviewed translations, legal/privacy text, content permissions, audio rights or a production database have been approved.

## Production release sequence

1. In Render, create the managed PostgreSQL database and attach its internal connection string as `DATABASE_URL` to the API service.
2. Set a long random `ADMIN_TOKEN` and exact comma-separated `APP_ALLOWED_ORIGINS` on the API service. Do not put secrets in `site/assets/js/config.js`.
3. Set `site/assets/js/config.js` `apiBaseUrl` to the deployed API base URL and commit that public URL (it is not a secret).
4. In repository **Settings → Pages → Build and deployment**, change **Source** to **GitHub Actions**. The repository was previously using branch-based Pages publishing, which can publish on a push without this release gate. Do not treat Pages as gate-controlled until this setting is changed.
5. Configure GitHub repository **Settings → Environments → production**. Require an authorised reviewer for production releases.
6. Add these secrets to the GitHub `production` environment:
   - `RENDER_DEPLOY_HOOK_URL`: the Render API service deploy hook.
   - `LIVE_API_BASE_URL`: deployed API base URL, without a trailing slash.
   - `LIVE_SITE_URL`: GitHub Pages URL.
   - `RENDER_STATIC_DEPLOY_HOOK_URL`: Render static-site deploy hook URL.
   - `LIVE_RENDER_SITE_URL`: Render static-site URL.
6. In Render, turn off automatic deploys for the API service if the deploy hook is to be the only production release path. Otherwise a push to the tracked branch may deploy before this gate.
8. Run **Actions → Comprehensive go-live gate → Run workflow**, select `publish_pages = true`, and submit. The production environment reviewer must approve the job.
9. The workflow triggers both Render API and Render static-site deploy hooks, waits for `/api/v1/health/ready`, checks both public sites, and verifies that unauthenticated organiser access returns HTTP 401. Only then does it publish the GitHub Pages site.
10. Confirm the deployment in GitHub Actions and Render. Run a supervised end-to-end registration and feedback test with consent using an agreed test record, then delete the test record according to the retention policy.

## Important technical distinction

The live readiness endpoint requires both a configured database and organiser access token and runs `SELECT 1` against PostgreSQL. This is stronger than checking whether a connection string exists. It does not create test participants or feedback records.

The current organiser API still uses a single shared bearer token. It is not named-user authentication or role-based access control. Before collecting real participant data at scale, replace it with named accounts, least-privilege roles, secure session/token rotation, audit logs and account recovery.

## Human approvals before launch

- Have fluent local speakers review Saki Yorùbá and deep Yorùbá; current translations are starter coverage, not full-site localisation.
- Confirm privacy notice wording, data controller/contact details, retention schedule and deletion process.
- Confirm permission for any public logos, partner names, photographs, music and the Wale Waves recording. Audio is optional until an authorised recording is supplied.
- Confirm event permissions, accessibility, safeguarding, crowd management and emergency arrangements before announcing a physical gratitude walk.
- Review accessibility manually with keyboard and screen-reader users, and test on real mobile devices and supported browsers.
- Verify database backups/restore, monitoring, rate limiting, abuse handling and incident response.

## Gate outcomes

- **CI pass:** automated source checks and ZIP packaging passed.
- **Production release pass:** production reviewer approved; Render deploy hook accepted; API database readiness passed; public site returned HTTP 200; organiser endpoint rejected unauthenticated access; GitHub Pages deployment completed.
- **Blocked:** any required check fails, a secret is missing, the live API is not database-ready, or an approval is declined.

No workflow can promise perfection. A passing gate means the defined checks passed at that commit and deployment; ongoing monitoring and periodic security review remain necessary.


## Current Pages source setting

A branch-based Pages build ran after the release-gate change was merged. This confirms the repository's Pages source is still capable of publishing directly from the branch. The release gate cannot control that branch-based mechanism. Switch Pages **Source** to **GitHub Actions** as described above; after that, only the gated workflow's deploy-pages job should publish through the configured Actions environment.


## Five-minute Facebook and Instagram hashtag monitoring

The Render cron service `oyo-youth-meta-sync` is scheduled with `*/5 * * * *`. It stores timestamped snapshots and computes new matching posts/media and engagement changes against the previous successful snapshot. The public API reads the latest stored snapshot; the landing page and community dashboard poll that API every five minutes.

Configure these Render cron environment variables securely:
- `DATABASE_URL`: the production Supabase Postgres connection string.
- `META_PAGE_ID`: the Facebook Page ID.
- `META_PAGE_ACCESS_TOKEN`: a long-lived Page access token with the approved Page permissions.
- `META_IG_USER_ID`: optional Instagram professional-account ID connected to that Facebook Page.
- `META_GRAPH_API_VERSION`: the currently supported Graph API version approved for the Meta app.
- `META_POST_LIMIT`: recent Facebook Page posts scanned per run (maximum 100).
- `META_IG_MEDIA_LIMIT`: recent Instagram hashtag media requested per hashtag (maximum 50).

Instagram hashtag lookup requires an eligible professional Instagram account connected to the Page, a Meta app with the relevant approved permissions and access, and an API version that supports the hashtag-search endpoints. If Instagram credentials or permissions are missing, Facebook sync continues and Instagram is explicitly marked unavailable.

**Coverage and precision limits:** the Facebook counter scans only the connected Page's most recent posts up to the configured limit; it is not a census of all public Facebook posts using the hashtags. Instagram counters cover only recent public media returned by Meta's hashtag-search API; they are not a census of Instagram. The five-minute schedule is the polling cadence, not a guarantee that Meta's underlying metrics or search index refresh every five minutes. Incremental counts compare adjacent successful snapshots. Reach/impressions must not be inferred from post counts or engagement; only display them if an eligible authorised Page Insights response is added and verified. The UI must always show last successful sync time and source coverage.
