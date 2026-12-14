# IBADAN ANTHEM – OYO YOUTH CREATIVE HUB

Neutral civic and creative participation platform prototype.

## Contents
- `site/index.html`: responsive static landing page
- `colab/ibadan_anthem_development.ipynb`: Google Colab starter notebook
- `render.yaml`: optional Render Blueprint for a static site
- `.nojekyll`: GitHub Pages helper

## Deploy to GitHub Pages
1. Create a public GitHub repository named `apm-youngs-campaign-advert.github.io` under the account that owns the desired Pages URL.
2. Upload the contents of this project (the `site` folder contents should be at repository root, or configure Pages to publish `/site`).
3. In Settings → Pages, choose Deploy from a branch, `main`, and `/ (root)` if `index.html` is in root.
4. The expected URL is `https://apm-youngs-campaign-advert.github.io/` only if the repository owner is `apm-youngs-campaign-advert`.

## Deploy to Render
- Create a new Static Site connected to the same Git repository.
- Build command: leave blank (or `echo "Static site"` if required by UI).
- Publish directory: `site` if using this package layout; use `.` if the site files are moved to repository root.
- Enable auto-deploy from `main`.

## Colab
Upload the notebook in `colab/` to Google Drive, then open with Google Colab. It includes project structure, validation, and deployment checklist cells.

## Production readiness
The form currently stores entries only in the visitor's browser via localStorage. It is not a production registration service. Before collecting real data, connect a secure backend, implement consent and retention controls, publish a privacy notice, add spam protection, and test accessibility/security.

## Team model
40 specialist role descriptions are included in the notebook, coordinated by one Project Director. These are role definitions, not actual hired staff or autonomous agents.

## Civic integrity
Keep civic information nonpartisan and source-attributed. Do not infer voter preferences, target political persuasion to demographic groups, or present unverified manifesto claims as facts.
