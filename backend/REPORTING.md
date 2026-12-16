# Analytics and PDF reporting

## Included

- The protected endpoint `GET /api/v1/admin/reports/summary.pdf` produces a downloadable PDF summary from the PostgreSQL database.
- The report contains aggregate participant and feedback counts, grouped interests/categories, and a weekly registration summary. It does not include participant names, email addresses, or free-text messages.
- Access requires the existing bootstrap admin bearer token. This is not a replacement for named accounts, MFA, RBAC, and audit logging before a public organiser portal is enabled.
- Python dependencies include pandas/NumPy for data analysis, ReportLab for PDF generation, and Google Cloud BigQuery, Cloud Storage, Analytics Data API and Auth clients for later authenticated GCP integrations.

## Local use

Install the backend dependencies from `backend/requirements.txt`, configure PostgreSQL and `ADMIN_TOKEN`, then start the FastAPI service. Request the PDF with an authorised bearer token:

```bash
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  http://127.0.0.1:8001/api/v1/admin/reports/summary.pdf \
  --output oyo-youth-community-summary.pdf
```

Do not expose the admin token in frontend JavaScript. The PDF endpoint is intended for a trusted server-side organiser workflow.

## Google Cloud analytics clients

Installing the client libraries does not create a Google Cloud project, enable APIs, grant IAM permissions, connect BigQuery datasets, or import website/social-platform data. Those steps require a project owner to configure billing, APIs, service identity and least-privilege IAM. BigQuery analysis uses actual imported/recorded data only; no live Facebook or hashtag metrics are fabricated.

Official Google Cloud guidance: https://docs.cloud.google.com/python/docs/reference/bigquery/latest
