"""静态洞察图表页（site/insights.html）与 analysis/output/ 产物的一致性校验。"""

from __future__ import annotations

import importlib.util
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def insights_mod():
    spec = importlib.util.spec_from_file_location(
        "build_insights", os.path.join(ROOT, "src", "build_insights.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_insights_payload_structure(insights_mod):
    p = insights_mod.load_payload()
    assert p["summary"]["n_goty"] == 20
    assert len(p["factors"]) >= 10
    assert len(p["goty_genres"]) >= 5
    assert len(p["studios"]) == 15
    assert len(p["games_pca"]) == 107
    assert len(p["affinity"]["top_games"]) == 10
    assert len(p["affinity"]["top_studios"]) == 10
    assert p["hotspot"]["years"][0] == 2006
    assert p["hotspot"]["years"][-1] == 2025


def test_insights_page_is_in_sync_with_analysis_output(insights_mod):
    expected = insights_mod.render(insights_mod.load_payload())
    with open(os.path.join(ROOT, "site", "insights.html"), encoding="utf-8") as f:
        assert f.read() == expected, (
            "site/insights.html 已过期，请运行 python3 src/build_insights.py"
        )


def test_insights_linked_from_home_and_sitemap():
    with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as f:
        assert 'href="insights.html"' in f.read()
    with open(os.path.join(ROOT, "site", "sitemap.xml"), encoding="utf-8") as f:
        assert "insights.html" in f.read()
