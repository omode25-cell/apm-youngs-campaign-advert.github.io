#!/usr/bin/env python3
"""Dependency-free quality checks for the published static site."""
from __future__ import annotations
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
INDEX = SITE / "index.html"
ERRORS: list[str] = []

class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.media = set(), [], []
        self.title = self.viewport = self.lang = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html": self.lang = bool(a.get("lang"))
        if tag == "meta" and a.get("name") == "viewport": self.viewport = True
        if tag == "title": self.title = True
        if a.get("id"): self.ids.add(a["id"])
        if tag == "a" and a.get("href"): self.links.append(a["href"].strip())
        if tag in ("img", "source") and a.get("src"): self.media.append(a["src"].strip())

def fail(message): ERRORS.append(message)

if not INDEX.is_file():
    fail("Missing published entry point: site/index.html")
else:
    html = INDEX.read_text(encoding="utf-8")
    parser = SiteParser()
    parser.feed(html)
    if not parser.lang: fail("HTML root must declare a language.")
    if not parser.viewport: fail("Responsive viewport meta tag is required.")
    if not parser.title: fail("Page title is required.")
    for href in parser.links:
        if href.startswith("#"):
            if href[1:] and href[1:] not in parser.ids: fail(f"Broken in-page anchor: {href}")
        elif not href.startswith(("https://", "http://", "mailto:", "tel:", "javascript:")):
            target = (SITE / href.split("#", 1)[0].split("?", 1)[0]).resolve()
            if not target.is_relative_to(SITE.resolve()): fail(f"Link escapes site directory: {href}")
            elif not target.exists(): fail(f"Missing local link target: {href}")
    for src in parser.media:
        if not src.startswith(("https://", "http://", "data:")):
            target = (INDEX.parent / src).resolve()
            if not target.is_relative_to(SITE.resolve()) or not target.exists():
                fail(f"Missing or unsafe media path: {src}")
    if len(html) < 1000: fail("Published homepage looks unexpectedly small.")
    if re.search(r"(api[_-]?key|secret|password)\\s*[:=]\\s*['\"][A-Za-z0-9_\\-/+=]{16,}", html, re.I):
        fail("Possible hard-coded credential found in homepage.")

if ERRORS:
    print("QUALITY GATE FAILED")
    for error in ERRORS: print(" - " + error)
    sys.exit(1)
print("QUALITY GATE PASSED")
