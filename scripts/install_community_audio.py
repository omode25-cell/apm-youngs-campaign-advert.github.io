#!/usr/bin/env python3
"""Install the authorised community MP3 into an Ibadan Anthem source tree or ZIP.

Examples:
  python scripts/install_community_audio.py --project /content/ibadan-workspace --audio /content/Wale-Waves.mp3
  python scripts/install_community_audio.py --zip /content/ibadan-anthem.zip --audio /content/Wale-Waves.mp3

The script never downloads, invents, or substitutes music. It accepts a supplied
MP3, validates its container signature, installs it under site/assets/audio/,
activates the player source in i18n.js, and creates a refreshed ZIP archive.
"""
from __future__ import annotations

import argparse
import shutil
import tempfile
import zipfile
from pathlib import Path

TARGET_REL = Path("site/assets/audio/wale-waves-community-announcement.mp3")
JS_REL = Path("site/assets/js/i18n.js")
SOURCE_MARKER = 'const COMMUNITY_AUDIO_SOURCE = ""; // Set by scripts/install_community_audio.py after an authorised MP3 is supplied.'
ACTIVE_MARKER = 'const COMMUNITY_AUDIO_SOURCE = "assets/audio/wale-waves-community-announcement.mp3"; // Set by scripts/install_community_audio.py after an authorised MP3 is supplied.'


def validate_mp3(path: Path) -> None:
    if not path.is_file() or path.stat().st_size < 1024:
        raise ValueError("Select the actual MP3 recording (at least 1 KB).")
    with path.open("rb") as stream:
        head = stream.read(3)
    if head != b"ID3" and not (len(head) == 3 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
        raise ValueError("The supplied file does not have a recognised MP3 ID3/frame signature.")


def safe_extract(archive: Path, target: Path) -> None:
    root = target.resolve()
    with zipfile.ZipFile(archive) as zf:
        for item in zf.infolist():
            destination = (target / item.filename).resolve()
            if destination != root and root not in destination.parents:
                raise ValueError(f"Unsafe ZIP member path: {item.filename}")
        zf.extractall(target)


def find_project(root: Path) -> Path:
    candidates = [root, *[p for p in root.rglob("site") if p.is_dir()]]
    for candidate in candidates:
        if (candidate / JS_REL).is_file():
            return candidate
    raise FileNotFoundError(f"Could not find {JS_REL} under {root}")


def install(project: Path, audio: Path) -> None:
    js_path = project / JS_REL
    content = js_path.read_text(encoding="utf-8")
    if SOURCE_MARKER in content:
        content = content.replace(SOURCE_MARKER, ACTIVE_MARKER, 1)
    elif ACTIVE_MARKER not in content:
        raise RuntimeError("Expected audio source marker not found; refusing to overwrite unknown player code.")
    target = project / TARGET_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(audio, target)
    js_path.write_text(content, encoding="utf-8")
    print(f"Installed audio: {target}")
    print(f"Activated player source in: {js_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--project", type=Path, help="Existing project root containing site/")
    group.add_argument("--zip", type=Path, help="Existing project ZIP to update")
    parser.add_argument("--audio", required=True, type=Path, help="Authorised MP3 recording supplied by the project owner")
    parser.add_argument("--output-zip", type=Path, help="Output ZIP path (defaults to <project>-with-audio.zip)")
    args = parser.parse_args()
    audio = args.audio.expanduser().resolve()
    validate_mp3(audio)

    if args.project:
        project = args.project.expanduser().resolve()
        if not project.is_dir():
            raise FileNotFoundError(project)
        install(find_project(project), audio)
        output = args.output_zip or (project.parent / f"{project.name}-with-audio.zip")
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in project.rglob("*"):
                if path.is_file() and ".git" not in path.parts:
                    zf.write(path, path.relative_to(project))
        print(f"Updated ZIP: {output.resolve()}")
        return

    archive = args.zip.expanduser().resolve()
    if not archive.is_file():
        raise FileNotFoundError(archive)
    output = args.output_zip or archive.with_name(archive.stem + "-with-audio.zip")
    with tempfile.TemporaryDirectory(prefix="ibadan-audio-") as temp:
        root = Path(temp) / "source"
        root.mkdir()
        safe_extract(archive, root)
        project = find_project(root)
        install(project, audio)
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in root.rglob("*"):
                if path.is_file():
                    zf.write(path, path.relative_to(root))
    print(f"Updated ZIP: {output.resolve()}")


if __name__ == "__main__":
    main()
