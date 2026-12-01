#!/usr/bin/env python3
"""Inject Cloudflare Web Analytics beacon into static HTML files.

Reads token from --token or CF_WEB_ANALYTICS_TOKEN environment variable.
Skips search-engine verification files (google*.html) and is idempotent.

Usage:
  CF_WEB_ANALYTICS_TOKEN=<token> python3 scripts/inject_cf_analytics.py _site
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
BEACON_MARKER = "static.cloudflareinsights.com/beacon.min.js"
BODY_CLOSE_RE = re.compile(r"</body>", re.IGNORECASE)


def build_snippet(token: str) -> str:
    if not TOKEN_RE.fullmatch(token):
        raise ValueError(f"Invalid Cloudflare Web Analytics token format: {token!r}")
    return (
        "<!-- Cloudflare Web Analytics -->"
        '<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
        f'data-cf-beacon=\'{{"token": "{token}"}}\'></script>'
        "<!-- End Cloudflare Web Analytics -->\n"
    )


def inject_html(html: str, token: str) -> tuple[str, bool]:
    """Return (updated_html, changed)."""
    if BEACON_MARKER in html:
        return html, False
    match = BODY_CLOSE_RE.search(html)
    if not match:
        return html, False
    snippet = build_snippet(token)
    idx = match.start()
    return html[:idx] + snippet + html[idx:], True


def inject_dir(site_dir: Path, token: str) -> list[Path]:
    """Inject beacon into HTML files under site_dir, returning modified paths."""
    build_snippet(token)  # validate once upfront
    modified: list[Path] = []
    for path in sorted(site_dir.glob("*.html")):
        if path.name.startswith("google"):
            continue
        original = path.read_text(encoding="utf-8")
        updated, changed = inject_html(original, token)
        if changed:
            path.write_text(updated, encoding="utf-8")
            modified.append(path)
    return modified


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inject Cloudflare Web Analytics beacon.")
    parser.add_argument("site_dir", type=Path, help="Built static site directory (e.g. _site)")
    parser.add_argument("--token", default=os.environ.get("CF_WEB_ANALYTICS_TOKEN", "").strip())
    args = parser.parse_args(argv)

    if not args.token:
        print("CF_WEB_ANALYTICS_TOKEN is empty; skipping injection.")
        return 0
    if not args.site_dir.is_dir():
        print(f"Directory not found: {args.site_dir}", file=sys.stderr)
        return 1

    modified = inject_dir(args.site_dir, args.token)
    print(f"Injected Cloudflare Web Analytics into {len(modified)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
