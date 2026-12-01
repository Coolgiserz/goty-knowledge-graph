"""Unit tests for scripts/inject_cf_analytics.py."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def cf_mod():
    spec = importlib.util.spec_from_file_location(
        "inject_cf_analytics", os.path.join(ROOT, "scripts", "inject_cf_analytics.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inject_html_adds_beacon_before_body_close(cf_mod):
    src = "<html><body><h1>Hi</h1></body></html>"
    out, changed = cf_mod.inject_html(src, "0123456789abcdef0123456789abcdef")
    assert changed is True
    assert 'src="https://static.cloudflareinsights.com/beacon.min.js"' in out
    assert 'data-cf-beacon=\'{"token": "0123456789abcdef0123456789abcdef"}\'' in out
    assert out.index("beacon.min.js") < out.index("</body>")


def test_inject_html_is_idempotent(cf_mod):
    src = "<html><body><h1>Hi</h1></body></html>"
    token = "0123456789abcdef0123456789abcdef"
    once, changed1 = cf_mod.inject_html(src, token)
    twice, changed2 = cf_mod.inject_html(once, token)
    assert changed1 is True
    assert changed2 is False
    assert once == twice


def test_inject_html_rejects_invalid_token(cf_mod):
    with pytest.raises(ValueError):
        cf_mod.inject_html("<html><body></body></html>", 'bad"token<script>')


def test_inject_dir_skips_google_verification_file(cf_mod, tmp_path: Path):
    (tmp_path / "index.html").write_text("<html><body>main</body></html>", encoding="utf-8")
    (tmp_path / "versus.html").write_text("<html><body>versus</body></html>", encoding="utf-8")
    (tmp_path / "googleaec9b9172776c3ae.html").write_text(
        "google-site-verification: googleaec9b9172776c3ae.html", encoding="utf-8"
    )

    modified = cf_mod.inject_dir(tmp_path, "abcdef0123456789abcdef0123456789")
    names = [p.name for p in modified]
    assert names == ["index.html", "versus.html"]
    assert "beacon.min.js" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "beacon.min.js" not in (tmp_path / "googleaec9b9172776c3ae.html").read_text(
        encoding="utf-8"
    )


def test_main_skips_when_token_empty(cf_mod, tmp_path: Path, monkeypatch):
    monkeypatch.delenv("CF_WEB_ANALYTICS_TOKEN", raising=False)
    (tmp_path / "index.html").write_text("<html><body>main</body></html>", encoding="utf-8")
    rc = cf_mod.main([str(tmp_path)])
    assert rc == 0
    assert "beacon.min.js" not in (tmp_path / "index.html").read_text(encoding="utf-8")
