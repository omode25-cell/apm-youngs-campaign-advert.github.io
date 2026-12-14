# Client approval, privacy and scale plan

## Release gates
1. Client sign-off: confirm purpose, lawful basis, privacy notice, retention, controller/processor roles, incident response, support contact, safeguarding, accessibility and local-government verification partners. Obtain legal review for Nigeria Data Protection Act 2023 and applicable NDPC guidance.
2. Controlled pilot: enable registration only after Firebase Authentication/admin setup, Firestore rules, backups, audit logging, rate limits, abuse controls and tested deletion/export workflow. Start with an invited cohort.
3. 25,000 registered users: realistic load tests, Firestore indexes/quotas, Cloud Run concurrency/max instances, CDN/static hosting, Cloud Armor, Monitoring alerts, budgets and quota alerts. 25,000 registered users is not 25,000 simultaneous connections.
4. 1 million users: architecture review, CDN cache-first frontend, partitioned aggregate analytics, Firestore hot-spot review, queues, disaster recovery, DDoS protections, privacy impact assessment and independent penetration test. One million concurrent users needs a separate load model, quota approvals and budget approval.

## Privacy by design
- Collect only contact and locality details needed; this starter does not collect NIN, BVN, passport images or ID document uploads.
- Civic learning answers are anonymous aggregate counters and are not connected to participant records.
- No party affiliation, candidate preference, voting intention, persuasion score or user-level political profile.
- Under-18s are excluded from identity verification and political surveys. Any future minor-facing programme needs specialist safeguarding/legal review and a separate child-safe consent flow.
- Use versioned consent, short retention, role-based access, encryption, audit trails, withdrawal/deletion and small-cell suppression.

## Google Cloud service map
Cloud Run API; Firestore; Firebase Authentication/Identity Platform; Cloud Tasks for retryable jobs; Pub/Sub only when a real consumer exists; Secret Manager; Artifact Registry; Cloud Build; Cloud Load Balancing, Cloud CDN and Cloud Armor; Cloud Logging, Monitoring and Error Reporting; Billing budgets and quota alerts; BigQuery only for de-identified aggregate reporting after governance approval.

## Cost controls
Begin with scale-to-zero Cloud Run, low Firestore usage, budgets and quotas. Alerts at 50/80/100% do not automatically cap spending. Avoid always-on minimum instances, multi-region writes and streaming analytics until load tests justify them. Obtain current region-specific pricing before approval.

## Implementation limits
API supports registration, locality-review status, admin overview and anonymous civic-learning aggregates. Both public collection endpoints are disabled by default. Official government identity verification, OTP, notification workers, automated deletion, production admin UI, full audit exports, Firestore rules/indexes and tested capacity are not yet implemented. This is a pilot foundation, not a production-certified KYC or million-concurrent-user system.
