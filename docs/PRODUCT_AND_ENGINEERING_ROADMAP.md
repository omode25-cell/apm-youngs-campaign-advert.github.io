# IBADAN ANTHEM — Product and Engineering Roadmap

## Product direction

Build a polished, accessible, trustworthy digital home for Oyo State creativity, youth opportunity, community activity and nonpartisan civic information.

The platform should help people discover and contribute to culture, creative work, skills, events, organisations and public-interest knowledge. It must not become a partisan campaign or a system for targeting political persuasion.

## Product pillars

1. **Culture and media** — music, film, photography, spoken word, heritage and community storytelling.
2. **Youth opportunity** — digital skills, workshops, innovation, creative enterprise and open calls.
3. **Community directory** — opt-in profiles for creatives, organisations, venues and partners.
4. **Events and opportunities** — searchable, category-based listings with dates, locations, organisers and clear status.
5. **Civic information** — plain-language explainers with primary sources, publication dates and review dates.
6. **Public accountability** — attributed public commitments, evidence links, timelines, progress notes and correction history.

## Delivery phases

### Phase 0 — Baseline and safety
- Confirm the published source of truth (site/) and deployment path.
- Run the Colab inventory and quality gate.
- Record current page structure, assets, broken links and browser-only data storage.
- Keep a clean Git history and make small, reversible commits.

### Phase 1 — Professional foundation
- Split the single-file prototype into maintainable HTML, CSS and JavaScript.
- Establish design tokens, reusable components and responsive layout rules.
- Add semantic landmarks, skip navigation, visible keyboard focus and reduced-motion support.
- Add page metadata, social sharing metadata, favicon and a consistent footer.
- Add automated link, HTML and accessibility checks.

### Phase 2 — Content architecture
- Define structured schemas for articles, categories, events, opportunities, profiles and civic resources.
- Create accessible listing and detail templates.
- Add search, filters, category navigation, pagination and empty states.
- Require editorial attribution, dates, image rights and moderation before publication.

### Phase 3 — Community workflows
- Build secure submission workflows with validation, consent, moderation and spam protection.
- Keep private contact information private; publish only content explicitly approved for public display.
- Provide privacy notice, retention/deletion process and contact route.
- Do not treat browser localStorage as a registration database.

### Phase 4 — Civic information and accountability
- Attribute claims to original sources and distinguish facts, analysis and opinion.
- Add publication/review dates, corrections policy and archived source documents.
- Keep the information nonpartisan and avoid demographic profiling or political persuasion targeting.

### Phase 5 — Production readiness
- Add browser-based smoke tests and accessibility checks.
- Set performance budgets and optimise images, fonts and scripts.
- Review dependencies, security headers, secret handling, backups and incident response.
- Verify deployments on the public Pages URL after each release.

## Release acceptance criteria

A feature is ready only when:
- It works on mobile, tablet and desktop layouts.
- It is keyboard accessible and has sensible screen-reader semantics.
- Navigation, filters, forms and empty/error states are tested.
- Content is sourced, dated and moderated where appropriate.
- No secrets or unnecessary personal data are exposed.
- Colab quality checks pass or documented exceptions are accepted.
- The deployed page is verified after GitHub Actions completes.

## Current known baseline

- The public site source is in site/index.html.
- The current implementation is a single-page HTML prototype with embedded CSS and JavaScript.
- The interest form stores entries in the visitor's browser only; it is not a shared or secure submission service.
- The Colab workbench is colab/ibadan_anthem_full_workbench.ipynb.
- GitHub Pages publishes the site/ directory using .github/workflows/deploy-github-pages.yml.

## Working method

Use Google Colab to clone the repository, inspect and edit files, preview changes, run quality checks and publish only approved paths. Keep GitHub as the canonical source. Make one coherent change per commit and verify the public site after deployment.
