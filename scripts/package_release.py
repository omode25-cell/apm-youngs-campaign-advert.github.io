#!/usr/bin/env python3
"""Create a reproducible, auditable ZIP of project source."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUTPUT = DIST / "oyo-youth-platform-source.zip"
EXCLUDED_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", "dist"}
EXCLUDED_FILES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
EXCLUDED_SUFFIXES = {".pyc", ".p12", ".pem", ".key"}

def excluded(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    return (any(part in EXCLUDED_DIRS for part in rel.parts)
            or path.name in EXCLUDED_FILES
            or path.name.startswith(".env.")
            or path.suffix.lower() in EXCLUDED_SUFFIXES)

DIST.mkdir(exist_ok=True)
files = sorted(p for p in ROOT.rglob("*") if p.is_file() and not excluded(p))
if not any(p.relative_to(ROOT).as_posix() == "site/index.html" for p in files):
    raise SystemExit("Cannot package: site/index.html is missing.")
manifest = []
with ZipFile(OUTPUT, "w", ZIP_DEFLATED, compresslevel=9) as archive:
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        archive.writestr(rel, data)
        manifest.append({"path": rel, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    archive.writestr("BUILD-MANIFEST.json", json.dumps({
        "name": "Oyo Youth Platform source package",
        "purpose": "Source snapshot; external services and credentials are not bundled.",
        "files": manifest
    }, indent=2) + "\n")
print(f"Created {OUTPUT.relative_to(ROOT)}")
print(f"Included {len(manifest)} files; {OUTPUT.stat().st_size} bytes.")
print("Private environment files, keys, caches and dependency folders were excluded.")
