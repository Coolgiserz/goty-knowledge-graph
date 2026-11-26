"""提名名单数据（data/raw/nominees.json）完整性 + 年度对决页面（site/versus.html）一致性。"""

from __future__ import annotations

import importlib.util
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_json(rel: str):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def nominees():
    return _load_json("data/raw/nominees.json")


@pytest.fixture(scope="module")
def graph():
    return _load_json("data/graph.json")


@pytest.fixture(scope="module")
def versus_mod():
    spec = importlib.util.spec_from_file_location(
        "build_versus", os.path.join(ROOT, "src", "build_versus.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_one_winner_per_year_and_no_duplicates(nominees):
    years = nominees["years"]
    assert [y["year"] for y in years] == sorted(y["year"] for y in years)
    for y in years:
        noms = y["nominees"]
        assert 4 <= len(noms) <= 6, y["year"]
        assert sum(1 for n in noms if n["won"]) == 1, y["year"]
        titles = [n["title"] for n in noms]
        assert len(titles) == len(set(titles)), f"{y['year']} 有重复提名"
        for n in noms:
            assert n["title"] and n["title_zh"] and n["studio"] and n["group"]
        assert y["source"].startswith("https://")


def test_winners_match_graph_goty(nominees, graph):
    """提名数据里的得主必须与知识图谱里的 20 届 GOTY 一一对应（防止两处事实来源漂移）。"""
    goty = {n["raw"]["year"]: n["raw"]["title"] for n in graph["nodes"] if n["group"] == "goty"}
    winners = {
        y["year"]: next(n["title"] for n in y["nominees"] if n["won"]) for y in nominees["years"]
    }
    assert winners.keys() == goty.keys()

    # 图谱中系列名可能带副标题差异，统一用小写去标点后比较
    def norm(s: str) -> str:
        return "".join(c for c in s.lower() if c.isalnum())

    mismatches = {y: (winners[y], goty[y]) for y in winners if norm(winners[y]) != norm(goty[y])}
    assert not mismatches, mismatches


def test_stats_are_consistent(versus_mod, nominees):
    st = versus_mod.compute_stats(nominees)
    assert st["n_entries"] == sum(len(y["nominees"]) for y in nominees["years"])
    assert st["n_losers"] == st["n_entries"] - st["n_years"] == st["n_entries"] - 20
    assert sum(r["wins"] for r in st["rows"]) == st["n_years"]
    assert sum(r["noms"] for r in st["rows"]) == st["n_entries"]
    for r in st["never_won"]:
        assert r["wins"] == 0 and r["noms"] >= versus_mod.MIN_NOMS_FOR_RATE


def test_versus_page_is_in_sync_with_data(versus_mod, nominees, graph):
    """已提交的 site/versus.html 必须等于由当前数据重新生成的结果（等价于 CI 的 'make site && git diff'）。"""
    expected = versus_mod.render(nominees, graph)
    with open(os.path.join(ROOT, "site", "versus.html"), encoding="utf-8") as f:
        assert f.read() == expected, "site/versus.html 已过期，请运行 python3 src/build_versus.py"


def test_versus_linked_from_home_and_sitemap():
    with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as f:
        assert 'href="versus.html"' in f.read()
    with open(os.path.join(ROOT, "site", "sitemap.xml"), encoding="utf-8") as f:
        assert "versus.html" in f.read()
