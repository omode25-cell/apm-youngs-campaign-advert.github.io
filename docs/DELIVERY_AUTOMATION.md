# Build, quality and ZIP release automation

## Workflows

- Quality gates runs on pushes to main and feature branches, pull requests into main, and manually. It checks the published site entry point, responsive metadata, local links and media paths, obvious inline credential patterns, and Python syntax.
- GitHub Pages deployment remains separate and publishes the site directory. It does not deploy a backend or provision external services.
- Build and publish project ZIP runs manually or when a release tag is pushed. It runs the quality gate, creates a source ZIP, verifies archive integrity, and uploads an artifact retained for 90 days.

## Run locally or in Colab

From the repository root run:

    python scripts/quality_gate.py
    python scripts/package_release.py

The resulting archive is dist/oyo-youth-platform-source.zip. It includes a SHA-256 manifest and excludes Git internals, virtual environments, caches, dependency folders, .env files and private-key material.

## Download the ZIP

1. Open the repository Actions tab.
2. Select Build and publish project ZIP.
3. Choose Run workflow on the branch to package.
4. Open the completed run and download the oyo-youth-platform-source artifact.

A tag such as release-2026.12.15 also starts the package workflow.

## Important project boundaries

This package is a source snapshot, not a claim that every future platform feature is production-ready. GitHub Pages hosts static files only. Secure participant registration, administrator accounts, persistent database storage, moderation queues and live social-platform listening require a separately deployed backend, database, platform API credentials and privacy/security review. Never place API keys or participant data in this repository or ZIP.

The current browser-only forms must not be represented as secure server registration. Live social analytics must use authorised platform APIs and show a disconnected state until credentials and permissions are configured.
