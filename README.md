# #OYOYOUTHMOB/LIZE

Oyo Youth Appreciation & Civic Participation Platform.

Website: https://omode25-cell.github.io/apm-youngs-campaign-advert.github.io/

## Repository contents
- `site/`: responsive public website and global design system.
- `site/cloud-deploy/`: protected cloud deployment launch centre.
- `backend/`: FastAPI API, Supabase Auth integration, PostgreSQL records, reporting and Meta sync.
- `supabase/`: database migrations.
- `infra/gcp/`: Google Cloud deployment helpers.
- `docs/`: cloud, deployment, capacity and operations runbooks.
- `.github/workflows/`: Pages deployment, validation, packaging and one-click Cloud Run deployment.

## Cloud architecture
- Website: GitHub Pages.
- API: Google Cloud Run.
- Database and authentication: Supabase PostgreSQL and Supabase Auth.
- File storage: Supabase Storage.
- Secrets: Google Secret Manager.
- Optional async/cache services: Redis/Valkey; provision separately when the worker workload is enabled.

The Cloud Run deployment is initiated from the protected GitHub Actions workflow. Read [One-click Google Cloud deployment](docs/ONE_CLICK_GOOGLE_CLOUD_DEPLOYMENT.md) and complete its one-time identity and secret setup before pressing Run workflow. The website never receives cloud credentials.

## Local development
Frontend:
```bash
python -m http.server 8000 --directory site
```
Backend:
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```
Configure local values using `backend/.env.example`; never commit `.env` or credentials. The frontend API URL is in `site/assets/js/config.js` and remains blank until a verified API URL is deliberately configured.

## Production ZIP
The GitHub Actions workflow `Build cloud-ready production ZIP` packages the website, API source, Supabase migrations, Google Cloud deployment workflow and runbooks. Download its `ibadan-anthem-cloud-production` artifact from the successful workflow run. The ZIP contains source and deployment configuration; it does not contain credentials or provision cloud resources by itself.

## Important production gates
- Complete Google Cloud billing, Workload Identity Federation, runtime service-account IAM and Secret Manager setup.
- Configure Supabase URL, database connection, Auth and Storage policies; apply reviewed migrations.
- Configure the verified public API URL in the frontend and test actual submissions.
- Configure Meta credentials/permissions and payment provider live credentials separately.
- Add named admin accounts, RBAC, MFA, audit trails, rate limiting, backups, restore tests and privacy/retention controls.
- Run staged load and endurance tests before making capacity claims. The 20,000-user profile is a test target, not a measured result.
- Do not collect political affiliation or use participant records for political targeting.

The platform is independent, nonpartisan and community-led. Do not imply government endorsement without written permission.
