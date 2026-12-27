# March Operations & Event-Day Readiness

## Locked event information
- Event: Oyo Youth Appreciation March.
- Date: Friday, 8 January 2027.
- Commencement: 10:00 a.m.
- Three independent route teams: Route A, Route B and Route C.
- Committee structure: 7 members per route, 21 in total.
- Route C Member 7 is assigned to central production at Mokola.
- Central broadcast studio: Mokola.
- Media architecture: 4 iPhone 12 Pro Max feeds per route, 12 total; central OBS; SRT contributions where configured; 1080p/30 fps target at 4–6 Mbps subject to tested uplink; local route recordings; director talkback and route supervisors.

## Application surfaces
- Home: registration, public information, community participation and links to event tools.
- Brain Sync: human-centred interaction standard; no EEG, brain reading or electrical connection.
- Live March: public broadcast player, moderated community media feed, member upload dashboard and coordinator stream-link control.
- March Control Centre: authenticated route status, persistent readiness checklist, incident reporting and escalation log.

## Access roles
The control centre uses Supabase Auth and the existing user_roles table. Permitted roles:
- field_agent: view operational status, complete route checklist items (not central items), and submit incident reports.
- coordinator: manage route statuses, checklists, review incidents and operate the existing live-stream settings.
- reviewer: view readiness and incidents, complete checklists, acknowledge/resolve incidents.
- administrator: full operational access and role assignment through the existing protected admin endpoint.

New crew accounts must be assigned a role by an administrator. Creating an account does not automatically grant operational access.

## New API endpoints
- GET /api/v1/march/ops — authenticated operations snapshot.
- PUT /api/v1/march/ops/checklist — save a checked/unchecked item by route and item key.
- PUT /api/v1/march/ops/routes — coordinator/admin route status.
- POST /api/v1/march/ops/incidents — submit a field incident.
- PATCH /api/v1/march/ops/incidents/{id}?status=acknowledged|resolved|open — reviewer/coordinator/admin incident handling.

Database tables are created by the existing FastAPI startup schema routine. They require the same configured Postgres database as the rest of the API.

## Deployment configuration required
1. Deploy the updated FastAPI service from the repository's backend/ directory.
2. Configure DATABASE_URL or SUPABASE_DB_URL, SUPABASE_URL, and SUPABASE_ANON_KEY as backend environment variables.
3. Configure the public browser values in site/assets/js/config.js: apiBaseUrl, supabaseUrl, and supabaseAnonKey. The anon key is public; never put service-role keys or admin tokens in the browser.
4. Apply the existing live-media Supabase migration and configure the march-media bucket as described in LIVE_MARCH_MEDIA_SETUP.md.
5. Assign each authorised user's Supabase UUID a role using the protected role-assignment workflow. Do not share a coordinator password.
6. Test sign-in, route access, checklist save/reload, incident submission and incident acknowledgement in staging.
7. Verify API readiness and the deployed public routes before event-day use.

## Event-day checklist categories represented in the dashboard
- Each route: seven-member committee/supervisor confirmation; four camera phones and operators; batteries; SRT contribution; local recording; director talkback; route safety and marshal briefing.
- Mokola: studio layout and zones; OBS scenes/graphics/audio; three incoming route feeds; 12×8 m footprint; generator/UPS/protected power; two 2HP AC units; storage and backups; internet/SRT; presenter/interview/camera/ICT/crew assignments; Route C Member 7 central-production assignment.

The dashboard is a record and coordination aid. A checkbox must be marked only after physical verification. A green dashboard does not certify permits, traffic control, medical cover, crowd safety, weather or network capacity.

## Emergency and privacy rules
- Urgent safety and medical events must be escalated immediately through the designated event lead/radio/phone and local emergency services. Do not rely on a web form for emergency response.
- Do not enter private medical details, personal phone numbers or sensitive information in incident notes.
- Keep participation voluntary and accessible. Do not infer mood, mental health or political views from app interactions.
- Confirm permits, safeguarding, first aid/medical cover, route access, public communication, accessibility, power, network and backup recordings with the responsible human leads.
