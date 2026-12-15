#!/usr/bin/env python3
"""Static release-readiness checks for the Oyo Youth Appreciation application."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

REQUIRED_FILES = [
    "index.html",
    "assets/css/global.css",
    "assets/css/language-audio.css",
    "assets/js/main.js",
    "assets/js/i18n.js",
    "assets/js/config.js",
]
REQUIRED_TRANSLATION_OPTIONS = {
    'value="en"': "English",
    'value="yo"': "Yorùbá",
    'value="saki"': "Saki Yorùbá",
    'value="deep"': "Deep Yorùbá",
}
REQUIRED_COPY = [
    "Oyo Youth", "gratitude-walk", "consent", "Independent",
    "community-led", "Civic Knowledge Centre",
]

class AuditParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.forms = []
        self.landmarks = set()
        self.title_seen = False
        self.lang = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in {"a", "link", "script"}:
            target = attrs.get("href") or attrs.get("src")
            if target:
                self.links.append(target)
        if tag == "form":
            self.forms.append(attrs.get("id", ""))
        if tag in {"header", "nav", "main", "footer"}:
            self.landmarks.add(tag)
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and data.strip():
            self.title_seen = True

def fail(message):
    print("FAIL:", message)
    return False

def main():
    failures = []
    for rel in REQUIRED_FILES:
        if not (SITE / rel).is_file():
            failures.append(f"Missing required file: site/{rel}")

    html_path = SITE / "index.html"
    if not html_path.exists():
        failures.append("Landing page is missing.")
    else:
        html = html_path.read_text(encoding="utf-8")
        parser = AuditParser()
        parser.feed(html)
        parser.close()
        if parser.lang != "en":
            failures.append("HTML root must declare lang=\"en\" as its default language.")
        if not parser.title_seen:
            failures.append("A non-empty page title is required.")
        for landmark in ("header", "nav", "main", "footer"):
            if landmark not in parser.landmarks:
                failures.append(f"Missing semantic {landmark} landmark.")
        duplicate_ids = [key for key, count in Counter(parser.ids).items() if count > 1]
        if duplicate_ids:
            failures.append("Duplicate HTML ids: " + ", ".join(duplicate_ids))
        for form_id in ("interestForm", "discussionForm"):
            if form_id not in parser.forms:
                failures.append(f"Required user journey form missing: {form_id}")
        for marker, label in REQUIRED_TRANSLATION_OPTIONS.items():
            if marker not in html:
                failures.append(f"Missing language option: {label}")
        for phrase in REQUIRED_COPY:
            if phrase.lower() not in html.lower():
                failures.append(f"Required landing-page content missing: {phrase}")
        for target in parser.links:
            if target.startswith(("#", "https://", "http://", "mailto:", "tel:", "javascript:")):
                continue
            path = urlsplit(target).path
            if not path:
                continue
            candidate = (SITE / path.lstrip("/"))
            if target.endswith("/") or candidate.is_dir():
                candidate = candidate / "index.html"
            if not candidate.exists():
                failures.append(f"Broken local page/asset reference: {target}")

    css = SITE / "assets/css/global.css"
    if css.exists():
        css_text = css.read_text(encoding="utf-8")
        if "@media" not in css_text:
            failures.append("Global CSS has no responsive media query.")
        if not any(token in css_text for token in ("prefers-reduced-motion", "focus-visible", ":focus")):
            failures.append("Global CSS must include visible keyboard-focus or reduced-motion handling.")

    i18n = SITE / "assets/js/i18n.js"
    if i18n.exists():
        js = i18n.read_text(encoding="utf-8")
        for code in ("en:", "yo:", "saki:", "deep:"):
            if code not in js:
                failures.append(f"Translation starter missing language block: {code}")

    config = SITE / "assets/js/config.js"
    if config.exists():
        cfg = config.read_text(encoding="utf-8")
        if "apiBaseUrl" not in cfg:
            failures.append("Frontend API configuration key apiBaseUrl is missing.")
        if "ADMIN_TOKEN" in cfg or "DATABASE_URL" in cfg:
            failures.append("A server-side secret name appears in public frontend configuration.")

    if failures:
        for item in failures:
            fail(item)
        print(f"Release readiness failed with {len(failures)} issue(s).")
        return 1
    print("Static release-readiness checks passed.")
    print("Note: translation coverage is starter-level; local-speaker sign-off remains a release approval.")
    print("Note: the community audio file is optional until an authorised recording is supplied.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
