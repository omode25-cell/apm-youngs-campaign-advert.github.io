#!/usr/bin/env python3
"""Build and verify a clean, deterministic cloud-production source ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

EXCLUDED_DIRS = {
    ".git", ".github-cache", ".venv", "venv", "env", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".cache", ".next", "coverage", "dist", "build",
}
EXCLUDED_NAMES = {
    ".env", ".env.local", ".env.production", ".env.development",
    "id_rsa", "id_ed25519", "credentials.json",
}
EXCLUDED_SUFFIXES = {
    ".pyc", ".pyo", ".pem", ".key", ".p12", ".pfx", ".keystore",
    ".jks", ".zip", ".log",
}
REQUIRED = (
    "site/index.html",
    "backend/main.py",
    "README.md",
)
MANIFEST_NAME = "BUILD-MANIFEST.json"
FIXED_TIME = (2020, 1, 1, 0, 0, 0)


def is_excluded(path: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in path.parts):
        return True
    name = path.name.lower()
    if name in EXCLUDED_NAMES or name.startswith(".env."):
        return True
    if path.suffix.lower() in EXCLUDED_SUFFIXES:
        return True
    if name.startswith("service-account") and path.suffix.lower() == ".json":
        return True
    return False


def collect_files(source: Path) -> list[Path]:
    files: list[Path] = []
    for path in source.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(source)
        if is_excluded(rel):
            continue
        if rel.as_posix() == MANIFEST_NAME:
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(source).as_posix())


def archive_info(name: str) -> ZipInfo:
    info = ZipInfo(name, date_time=FIXED_TIME)
    info.compress_type = ZIP_DEFLATED
    info.external_attr = (0o100644 & 0xFFFF) << 16
    info.create_system = 3
    return info


def build(source: Path, output: Path) -> None:
    source = source.resolve()
    output = output.resolve()
    if not source.is_dir():
        raise SystemExit(f"Source folder does not exist: {source}")
    missing = [name for name in REQUIRED if not (source / name).is_file()]
    if missing:
        raise SystemExit("Required source files are missing: " + ", ".join(missing))

    files = collect_files(source)
    manifest_files = []
    for path in files:
        data = path.read_bytes()
        manifest_files.append({
            "path": path.relative_to(source).as_posix(),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    manifest = {
        "package": "IBADAN ANTHEM — OYO YOUTH CREATIVE HUB",
        "format_version": 1,
        "purpose": "Cloud-production source bundle; external accounts, secrets and live services are not included.",
        "file_count": len(manifest_files),
        "files": manifest_files,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            rel = path.relative_to(source).as_posix()
            archive.writestr(archive_info(f"{source.name}/{rel}"), path.read_bytes())
        archive.writestr(
            archive_info(f"{source.name}/{MANIFEST_NAME}"),
            (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        )
    print(f"Created {output} with {len(files)} source files.")


def verify(archive_path: Path) -> None:
    archive_path = archive_path.resolve()
    if not archive_path.is_file():
        raise SystemExit(f"ZIP does not exist: {archive_path}")
    with ZipFile(archive_path) as archive:
        bad = archive.testzip()
        if bad:
            raise SystemExit(f"ZIP CRC check failed at: {bad}")
        names = set(archive.namelist())
        roots = {name.split("/", 1)[0] for name in names}
        if len(roots) != 1:
            raise SystemExit("ZIP must contain one clean top-level project folder.")
        root = next(iter(roots))
        required = {f"{root}/{name}" for name in REQUIRED}
        missing = sorted(required - names)
        if missing:
            raise SystemExit("ZIP missing required files: " + ", ".join(missing))
        manifest_path = f"{root}/{MANIFEST_NAME}"
        if manifest_path not in names:
            raise SystemExit("ZIP is missing BUILD-MANIFEST.json.")
        manifest = json.loads(archive.read(manifest_path))
        for item in manifest.get("files", []):
            name = f"{root}/{item['path']}"
            if name not in names:
                raise SystemExit(f"Manifest entry is missing from ZIP: {name}")
            data = archive.read(name)
            if len(data) != item["size"]:
                raise SystemExit(f"Size mismatch for {name}")
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise SystemExit(f"SHA-256 mismatch for {name}")
        forbidden = []
        for name in names:
            parts = Path(name).parts
            base = parts[-1].lower()
            if any(part in EXCLUDED_DIRS for part in parts):
                forbidden.append(name)
            elif base in EXCLUDED_NAMES or base.startswith(".env."):
                forbidden.append(name)
            elif Path(base).suffix.lower() in EXCLUDED_SUFFIXES:
                forbidden.append(name)
            elif base.startswith("service-account") and base.endswith(".json"):
                forbidden.append(name)
        if forbidden:
            raise SystemExit("ZIP contains excluded files: " + ", ".join(forbidden[:20]))
        if len(manifest.get("files", [])) != manifest.get("file_count"):
            raise SystemExit("Manifest file count is inconsistent.")
    print(f"ZIP verified: {len(manifest['files'])} files, integrity and SHA-256 manifest passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build_cmd = commands.add_parser("build")
    build_cmd.add_argument("--source", type=Path, required=True)
    build_cmd.add_argument("--output", type=Path, required=True)
    verify_cmd = commands.add_parser("verify")
    verify_cmd.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.source, args.output)
    else:
        verify(args.archive)


if __name__ == "__main__":
    main()
