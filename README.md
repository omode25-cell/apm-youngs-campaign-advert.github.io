# IBADAN ANTHEM — Oyo Youth Creative Hub

A neutral, nonpartisan civic and creative participation platform for Oyo State, Nigeria.

## Live website

https://omode25-cell.github.io/apm-youngs-campaign-advert.github.io/

## Repository structure

- `site/` — published static website source
- `colab/ibadan_anthem_full_workbench.ipynb` — Google Colab development, audit, preview and publishing workbench
- `docs/PRODUCT_AND_ENGINEERING_ROADMAP.md` — product direction, delivery phases and release criteria
- `.github/workflows/deploy-github-pages.yml` — deploys `site/` to GitHub Pages

## Develop with Google Colab

Open the [full IBADAN ANTHEM Colab workbench](https://colab.research.google.com/github/omode25-cell/apm-youngs-campaign-advert.github.io/blob/main/colab/ibadan_anthem_full_workbench.ipynb).

The workbench clones this repository, inventories files, safely extracts project ZIPs, audits the site, previews it, creates reports and can publish selected approved changes to GitHub. A GitHub token is requested privately at runtime; never commit a token to the notebook or repository.

## Deploy to GitHub Pages

GitHub Actions publishes the contents of `site/` when files in that directory or the deployment workflow change. Check the repository's Actions tab for the latest deployment result.

## Render

If using Render as a second hosting target, create a Static Site connected to this repository and set the publish directory to `site`. Configure and verify Render separately; the GitHub Pages workflow does not change Render settings.

## Production readiness

The current participation form is a prototype that stores data in the visitor's browser. It is not a production registration service. Before collecting real participant data, implement a secure backend, informed consent, a privacy notice, retention/deletion controls, moderation and spam protection.

## Civic integrity

Keep civic information nonpartisan and source-attributed. Date and link public claims to original documents, distinguish facts from analysis, and provide a corrections process. Do not profile people for political persuasion or target political messages by demographic group.
