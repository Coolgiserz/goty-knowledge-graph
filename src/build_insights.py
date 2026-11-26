#!/usr/bin/env python3
"""Build site/insights.html（数据挖掘洞察与交互图表）from analysis/output/*.

页面是纯静态自包含的（零外部 CDN，原生 SVG + CSS + 原生 JS），
同时在构建期预渲染关键洞察摘要，搜索引擎与无 JS 爬虫可直接读取。

Run from anywhere:
  python3 src/build_insights.py
"""

import csv
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "analysis/output")
OUT_PATH = os.path.join(ROOT, "site/insights.html")
SITE_URL = "https://weirdgiser.site/goty-knowledge-graph/"

FACTOR_LABELS = {
    "player_rating": "Metacritic 评分",
    "has_open_world": "开放世界标签",
    "gg_degree": "图谱连接度 (Degree)",
    "n_genres": "跨类型标签数",
    "gg_pagerank": "图谱 PageRank",
    "has_coop": "多人合作标签",
    "gg_clustering": "局部聚类系数",
    "studio_pagerank": "开发商 PageRank",
    "studio_n_games": "开发商作品数",
    "gg_betweenness": "图谱中介中心性",
    "has_online": "在线标签",
    "year": "发行年份",
}


def esc(x) -> str:
    return html.escape(str(x), quote=True) if x not in (None, "") else ""


def _read_json(name: str) -> dict:
    with open(os.path.join(OUT_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def _read_csv(name: str) -> list[dict]:
    with open(os.path.join(OUT_DIR, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_payload() -> dict:
    goty_profile = _read_json("goty_profile.json")
    hotspot_summary = _read_json("hotspot_summary.json")
    studio_style = _read_json("studio_style.json")
    cluster_profile = _read_json("cluster_profile.json")
    goty_affinity = _read_json("goty_affinity.json")
    community_profile = _read_json("community_profile.json")

    goty_genres = [
        {
            "genre": r["genre"],
            "share_goty": round(float(r["share_goty"]) * 100, 1),
            "share_all": round(float(r["share_all"]) * 100, 1),
            "overindex": float(r["overindex"]),
        }
        for r in _read_csv("goty_genre.csv")
        if float(r["share_goty"]) > 0
    ]

    studios = [
        {
            "id": r["studio_id"],
            "studio": r["studio"],
            "n_games": int(r["n_games"]),
            "community": int(r["dominant_community"]),
            "label": r["dominant_community_label"],
            "x": round(float(r["style_x"]), 4),
            "y": round(float(r["style_y"]), 4),
        }
        for r in _read_csv("studio_style.csv")
    ]

    hotspot_year: dict[str, dict[int, float]] = {}
    for r in _read_csv("hotspot_year.csv"):
        hotspot_year.setdefault(r["tag"], {})[int(r["year"])] = float(r["rolling_share"])

    games_pca = [
        {
            "id": r["game_id"],
            "title": r["title_zh"],
            "studio": r["developer"],
            "year": int(float(r["year"])) if r["year"] else None,
            "rating": float(r["player_rating"]) if r["player_rating"] else None,
            "is_goty": r["is_goty"] in ("1", "True", "true"),
            "cluster": int(r["cluster"]),
            "x": round(float(r["pca_x"]), 4),
            "y": round(float(r["pca_y"]), 4),
        }
        for r in _read_csv("clusters.csv")
    ]

    factors = [
        {
            "key": f["factor"],
            "label": FACTOR_LABELS.get(f["factor"], f["factor"]),
            "d": round(float(f["cohen_d"]), 3),
            "mean_goty": round(float(f["mean_goty"]), 3),
            "mean_other": round(float(f["mean_other"]), 3),
        }
        for f in goty_profile["factors"]
    ]

    return {
        "summary": goty_profile["summary"],
        "factors": factors,
        "goty_genres": goty_genres,
        "hotspot": {
            "years": hotspot_summary["years"],
            "series": hotspot_year,
            "rising": hotspot_summary["rising"],
            "falling": hotspot_summary["falling"],
        },
        "studios": studios,
        "studio_pairs": studio_style["top_pairs_rw"][:8],
        "cluster_meta": {
            "best_k": cluster_profile["best_k"],
            "silhouette": round(
                float(cluster_profile["silhouette"][str(cluster_profile["best_k"])]), 3
            ),
            "profiles": cluster_profile["profiles"],
        },
        "games_pca": games_pca,
        "affinity": {
            "top_games": goty_affinity["top_games"],
            "top_studios": goty_affinity["top_studios"],
        },
        "community_meta": {
            "method": community_profile["method"],
            "n_communities": community_profile["n_communities"],
            "modularity": community_profile["quality"]["modularity"],
        },
    }


def render(payload: dict) -> str:
    s = payload["summary"]
    data_json = json.dumps(payload, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    ow_goty = round(s["open_world_rate"][0] * 100)
    ow_other = round(s["open_world_rate"][1] * 100, 1)
    coop_goty = round(s["coop_rate"][0] * 100)
    coop_other = round(s["coop_rate"][1] * 100, 1)

    desc = (
        f"基于 {s['n_goty']} 届年度最佳游戏与 {s['n_goty'] + s['n_other']} 款作品的图数据挖掘交互图表："
        f"GOTY 区分度因子、类型过指数、2006–2025 时代热点演化、开发商风格图谱与 PCA 聚类分布。"
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>数据挖掘洞察与图表 · GOTY 知识图谱</title>
<meta name="description" content="{esc(desc)}"/>
<link rel="canonical" href="{SITE_URL}insights.html"/>
<meta property="og:title" content="数据挖掘洞察与图表 · GOTY 知识图谱"/>
<meta property="og:description" content="{esc(desc)}"/>
<meta property="og:type" content="website"/>
<meta property="og:url" content="{SITE_URL}insights.html"/>
<style>
:root{{--bg:#0f1115;--panel:#171a21;--panel2:#1f232c;--line:#2a2f3a;--txt:#e8eaed;--muted:#9aa3b2;--gold:#f5b301;--blue:#3b82f6;--green:#22c55e;--red:#ef4444;--purple:#a855f7}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--txt);line-height:1.55;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}}
a{{color:var(--gold)}}
header.top{{padding:18px 20px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#171a21,#0f1115)}}
.nav-links{{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:8px;font-size:13px}}
.nav-links a{{text-decoration:none}}
header.top h1{{margin:0;font-size:20px}} header.top h1 .c{{color:var(--gold)}}
.sub{{color:var(--muted);font-size:13px;margin-top:6px;max-width:74ch}}
.chips{{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap}}
.chip{{background:var(--panel2);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:12px;color:var(--muted)}}
.chip b{{color:var(--txt)}}
main{{max-width:1200px;margin:0 auto;padding:20px}}
.toc{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px}}
.toc a{{font-size:12px;text-decoration:none;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:4px 12px;background:var(--panel)}}
.toc a:hover{{border-color:var(--gold);color:var(--txt)}}
.tldr{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-bottom:22px}}
.kpi{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.kpi h3{{margin:0 0 6px;font-size:13px;color:var(--gold)}}
.kpi p{{margin:0;font-size:13px;color:var(--txt)}}
.kpi small{{display:block;margin-top:6px;color:var(--muted);font-size:12px}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:16px;margin-bottom:16px}}
@media (max-width:540px){{.grid2{{grid-template-columns:1fr}}}}
.panel{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:16px;scroll-margin-top:16px}}
.panel h2{{margin:0 0 4px;font-size:16px}}
.panel .desc{{margin:0 0 12px;color:var(--muted);font-size:12px}}
.pills{{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}}
.pill{{cursor:pointer;border:1px solid var(--line);background:var(--panel2);color:var(--muted);border-radius:999px;padding:3px 10px;font-size:12px;user-select:none}}
.pill.on{{color:var(--txt);border-color:var(--gold);background:rgba(245,179,1,.14)}}
.svg-wrap{{width:100%;overflow-x:auto}}
svg.chart{{width:100%;height:auto;display:block;font-family:inherit}}
.cluster-info{{margin-top:10px;padding:10px 12px;background:var(--panel2);border:1px solid var(--line);border-radius:8px;font-size:12px;color:var(--muted)}}
.cluster-info b{{color:var(--txt)}}
.pairs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:8px;margin-top:12px}}
.pair{{display:flex;justify-content:space-between;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font-size:12px}}
.pair b{{color:var(--gold)}}
.tip{{position:fixed;pointer-events:none;z-index:50;background:#0b0d11;border:1px solid var(--gold);border-radius:8px;padding:8px 10px;font-size:12px;color:var(--txt);box-shadow:0 8px 24px rgba(0,0,0,.5);max-width:280px;display:none}}
.foot{{margin-top:28px;padding:16px 20px;border-top:1px solid var(--line);color:var(--muted);font-size:12px}}
.foot p{{max-width:92ch;margin:4px 0}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
</style>
</head>
<body>
<header class="top">
  <div class="nav-links">
    <a href="./">← 返回知识图谱</a>
    <a href="versus.html">年度对决（得主与落选者）→</a>
  </div>
  <h1><span class="c">数据挖掘</span>洞察与交互图表</h1>
  <div class="sub">把离线图挖掘流水线（<code>analysis/output/</code>）的结果搬到纯静态页面：用可交互的 SVG 图表回答「GOTY 靠什么脱颖而出」「审美如何随时代迁移」「哪些工作室风格最像」。</div>
  <div class="chips">
    <span class="chip"><b>{s["n_goty"] + s["n_other"]}</b> 款游戏</span>
    <span class="chip"><b>{s["n_goty"]}</b> 届 GOTY</span>
    <span class="chip"><b>{s["avg_rating_goty"]}</b> vs <b>{s["avg_rating_other"]}</b> Metacritic 均分</span>
    <span class="chip"><b>{payload["community_meta"]["n_communities"]}</b> 个 Louvain 社区（Q={payload["community_meta"]["modularity"]}）</span>
  </div>
</header>
<main>
  <nav class="toc" aria-label="图表导航">
    <a href="#sec-factors">1. GOTY 区分度因子</a>
    <a href="#sec-genres">2. 类型过指数</a>
    <a href="#sec-hotspot">3. 时代热点演化</a>
    <a href="#sec-studio">4. 开发商风格图谱</a>
    <a href="#sec-pca">5. 游戏聚类 PCA</a>
    <a href="#sec-affinity">6. GOTY 品味亲和度</a>
  </nav>

  <section class="tldr" aria-label="核心结论">
    <div class="kpi"><h3>90+ 评分是强区分项</h3>
      <p>GOTY 均分 <b>{s["avg_rating_goty"]}</b>，开发商其他作品 <b>{s["avg_rating_other"]}</b>（Cohen's d = 0.98）。</p>
      <small>Metacritic 媒体均分是所有特征里区分度最高的一维。</small></div>
    <div class="kpi"><h3>开放世界过指数</h3>
      <p>GOTY 中 <b>{ow_goty}%</b> 带开放世界标签，非 GOTY 仅 <b>{ow_other}%</b>（d = 0.72）。</p>
      <small>但在后十年（2016–2025）占比从 70% 回落至 20%。</small></div>
    <div class="kpi"><h3>多人合作在近年崛起</h3>
      <p>GOTY 中多人合作占比从前十年 0% 升至后十年 <b>30%</b>（{coop_goty}% vs {coop_other}%）。</p>
      <small>如《双人成行》《博德之门3》反映出合作体验的升温。</small></div>
    <div class="kpi"><h3>跨度 {payload["cluster_meta"]["best_k"]} 大聚类</h3>
      <p>107 款游戏在 PCA 空间聚为 {payload["cluster_meta"]["best_k"]} 簇（轮廓系数 {payload["cluster_meta"]["silhouette"]}）。</p>
      <small>悬停任意点或切换聚类，可查看每簇的 GOTY 命中率。</small></div>
  </section>

  <div class="grid2">
    <section class="panel" id="sec-factors">
      <h2>1. 什么特征最能区分 GOTY？</h2>
      <p class="desc">Cohen's d 效应量（金色 = GOTY 显著更高，红色 = 更低）。悬停条形查看均值对比。</p>
      <div class="svg-wrap"><svg class="chart" id="chartFactors" viewBox="0 0 540 340"></svg></div>
    </section>

    <section class="panel" id="sec-genres">
      <h2>2. 类型过指数（GOTY 占比 vs 全样本占比）</h2>
      <p class="desc">按过指数（GOTY 占比 ÷ 全样本占比）排序，仅展示至少有 1 款 GOTY 的类型。</p>
      <div class="svg-wrap"><svg class="chart" id="chartGenres" viewBox="0 0 540 340"></svg></div>
    </section>
  </div>

  <section class="panel" id="sec-hotspot">
    <h2>3. 时代热点演化（2006–2025 滚动占比 %）</h2>
    <p class="desc">点击标签开关曲线；移动鼠标查看每年的滚动占比。前十年 vs 后十年变化最剧烈：开放世界 -50pp，多人合作 +30pp。</p>
    <div class="pills" id="hotspotPills"></div>
    <div class="svg-wrap"><svg class="chart" id="chartHotspot" viewBox="0 0 960 300"></svg></div>
  </section>

  <div class="grid2">
    <section class="panel" id="sec-studio">
      <h2>4. 15 家开发商风格空间（随机游走嵌入）</h2>
      <p class="desc">气泡大小代表收录作品数；位置越近，类型与结构越相似。下方列出随机游走相似度最高的开发商对。</p>
      <div class="svg-wrap"><svg class="chart" id="chartStudios" viewBox="0 0 540 360"></svg></div>
      <div class="pairs" id="studioPairs"></div>
    </section>

    <section class="panel" id="sec-pca">
      <h2>5. 107 款游戏聚类 PCA 分布</h2>
      <p class="desc">星形 ★ = GOTY 得主，圆点 ● = 开发商其他作品。点击聚类标签可单独高亮该簇。</p>
      <div class="pills" id="clusterPills"></div>
      <div class="svg-wrap"><svg class="chart" id="chartPCA" viewBox="0 0 540 340"></svg></div>
      <div class="cluster-info" id="clusterInfo">点击上方聚类编号可查看该簇统计（样本数、GOTY 命中率、均分与代表作）。</div>
    </section>
  </div>

  <section class="panel" id="sec-affinity">
    <h2>6. GOTY 品味亲和度 Top 10（Personalized PageRank）</h2>
    <p class="desc">以 20 款 GOTY 为种子节点在知识图谱中做随机游走，得分越高的非 GOTY 作品与得主生态位越接近。</p>
    <div class="grid2" style="margin-bottom:0">
      <div class="svg-wrap"><svg class="chart" id="chartAffGames" viewBox="0 0 520 300"></svg></div>
      <div class="svg-wrap"><svg class="chart" id="chartAffStudios" viewBox="0 0 520 300"></svg></div>
    </div>
  </section>
</main>
<div class="tip" id="tip"></div>
<div class="foot">
  <p>数据来源：<code>analysis/output/</code>（由 <code>data/graph.json</code> 离线挖掘生成，样本量 N={s["n_goty"] + s["n_other"]}，GOTY=20）。</p>
  <p>方法说明：小样本（每年 1 款得主）下所有指标均为探索性描述，不作因果推断。
  <a href="./">返回知识图谱</a> · <a href="versus.html">年度对决</a> · <a href="https://github.com/Coolgiserz/goty-knowledge-graph" target="_blank" rel="noopener noreferrer">GitHub</a></p>
</div>
<script>
const D = {data_json};
(function(){{
  const NS = "http://www.w3.org/2000/svg";
  const tip = document.getElementById("tip");
  const PAL = ["#f5b301","#3b82f6","#22c55e","#a855f7","#ef4444","#06b6d4","#f97316","#ec4899","#84cc16","#eab308"];
  function el(tag, attrs, text){{
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  }}
  function showTip(ev, html){{
    tip.innerHTML = html;
    tip.style.display = "block";
    const x = Math.min(window.innerWidth - 290, ev.clientX + 12);
    const y = Math.min(window.innerHeight - 100, ev.clientY + 12);
    tip.style.left = Math.max(8, x) + "px";
    tip.style.top = Math.max(8, y) + "px";
  }}
  function hideTip(){{ tip.style.display = "none"; }}
  function bindTip(node, html){{
    node.style.cursor = "pointer";
    node.addEventListener("mousemove", e => showTip(e, html));
    node.addEventListener("mouseleave", hideTip);
  }}

  // 1. Cohen's d
  (function(){{
    const svg = document.getElementById("chartFactors");
    const rows = D.factors;
    const ml = 148, mr = 42, mt = 14, mb = 22, w = 540 - ml - mr, rh = 24;
    const zeroX = ml + w * 0.35;
    const maxPos = 1.05;
    const scale = (w * 0.65) / maxPos;
    svg.appendChild(el("line", {{x1:zeroX, y1:mt, x2:zeroX, y2:mt+rows.length*rh, stroke:"#475569", "stroke-dasharray":"3,3"}}));
    rows.forEach((f, i) => {{
      const y = mt + i * rh;
      svg.appendChild(el("text", {{x:ml-8, y:y+15, "text-anchor":"end", fill:"#cbd5e1", "font-size":11}}, f.label));
      const bw = Math.abs(f.d) * scale;
      const x = f.d >= 0 ? zeroX : zeroX - bw;
      const bar = el("rect", {{x, y:y+4, width:Math.max(2, bw), height:15, rx:3, fill:f.d>=0?"#f5b301":"#ef4444", opacity:0.9}});
      bindTip(bar, `<b>${{f.label}}</b><br>Cohen's d: ${{f.d}}<br>GOTY 均值: ${{f.mean_goty}}<br>其他作品均值: ${{f.mean_other}}`);
      svg.appendChild(bar);
      svg.appendChild(el("text", {{x:f.d>=0?x+bw+5:x-5, y:y+15, "text-anchor":f.d>=0?"start":"end", fill:"#9aa3b2", "font-size":10}}, (f.d>=0?"+":"")+f.d.toFixed(2)));
    }});
  }})();

  // 2. Genre Overindex
  (function(){{
    const svg = document.getElementById("chartGenres");
    const rows = D.goty_genres;
    const ml = 112, mr = 58, mt = 18, rh = 25, w = 540 - ml - mr;
    const maxP = 65;
    // Legend
    svg.appendChild(el("rect", {{x:ml, y:2, width:10, height:8, fill:"#f5b301"}}));
    svg.appendChild(el("text", {{x:ml+14, y:10, fill:"#cbd5e1", "font-size":10}}, "GOTY 占比"));
    svg.appendChild(el("rect", {{x:ml+84, y:2, width:10, height:8, fill:"#3b82f6"}}));
    svg.appendChild(el("text", {{x:ml+98, y:10, fill:"#cbd5e1", "font-size":10}}, "全样本占比"));
    rows.forEach((r, i) => {{
      const y = mt + i * rh;
      svg.appendChild(el("text", {{x:ml-8, y:y+14, "text-anchor":"end", fill:"#cbd5e1", "font-size":11}}, r.genre));
      const w1 = (r.share_goty / maxP) * w;
      const w2 = (r.share_all / maxP) * w;
      const g = el("g", {{}});
      g.appendChild(el("rect", {{x:ml, y:y+3, width:Math.max(2,w1), height:8, rx:2, fill:"#f5b301"}}));
      g.appendChild(el("rect", {{x:ml, y:y+13, width:Math.max(2,w2), height:7, rx:2, fill:"#3b82f6", opacity:0.85}}));
      bindTip(g, `<b>${{r.genre}}</b><br>GOTY 占比: ${{r.share_goty}}%<br>全样本占比: ${{r.share_all}}%<br>过指数: ×${{r.overindex}}`);
      svg.appendChild(g);
      svg.appendChild(el("text", {{x:ml+Math.max(w1,w2)+6, y:y+14, fill:"#f5b301", "font-size":10, "font-weight":600}}, "×"+r.overindex));
    }});
  }})();

  // 3. Hotspot Evolution
  (function(){{
    const svg = document.getElementById("chartHotspot");
    const pills = document.getElementById("hotspotPills");
    const tags = Object.keys(D.hotspot.series);
    const active = new Set(["开放世界","动作冒险","角色扮演","多人合作"]);
    const years = D.hotspot.years;
    const ml = 46, mr = 20, mt = 16, mb = 28, w = 960 - ml - mr, h = 300 - mt - mb;

    tags.forEach((tag, idx) => {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "pill" + (active.has(tag) ? " on" : "");
      const col = PAL[idx % PAL.length];
      btn.innerHTML = `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${{col}};margin-right:5px"></span>${{tag}}`;
      btn.onclick = () => {{
        if (active.has(tag)) {{ if (active.size > 1) active.delete(tag); }}
        else active.add(tag);
        btn.classList.toggle("on", active.has(tag));
        draw();
      }};
      pills.appendChild(btn);
    }});

    function draw(){{
      svg.innerHTML = "";
      [0,25,50,75,100].forEach(v => {{
        const y = mt + h - (v/100)*h;
        svg.appendChild(el("line", {{x1:ml, y1:y, x2:ml+w, y2:y, stroke:"#232834"}}));
        svg.appendChild(el("text", {{x:ml-6, y:y+4, "text-anchor":"end", fill:"#9aa3b2", "font-size":10}}, v+"%"));
      }});
      years.forEach((yr, i) => {{
        if (i % 2 === 0 || yr === years[years.length-1]) {{
          const x = ml + (i/(years.length-1))*w;
          svg.appendChild(el("text", {{x, y:mt+h+18, "text-anchor":"middle", fill:"#9aa3b2", "font-size":10}}, yr));
        }}
      }});
      tags.forEach((tag, idx) => {{
        if (!active.has(tag)) return;
        const col = PAL[idx % PAL.length];
        const ser = D.hotspot.series[tag];
        const pts = years.map((yr, i) => [ml + (i/(years.length-1))*w, mt + h - ((ser[yr]||0)/100)*h, yr, ser[yr]||0]);
        const d = pts.map((p,i) => (i===0?"M":"L")+p[0].toFixed(1)+","+p[1].toFixed(1)).join(" ");
        svg.appendChild(el("path", {{d, fill:"none", stroke:col, "stroke-width":2.3}}));
        pts.forEach(p => {{
          const dot = el("circle", {{cx:p[0], cy:p[1], r:3.5, fill:col}});
          bindTip(dot, `<b>${{tag}}</b> (${{p[2]}})<br>滚动占比: ${{p[3]}}%`);
          svg.appendChild(dot);
        }});
      }});
    }}
    draw();
  }})();

  // 4. Studio Style 2D Scatter
  (function(){{
    const svg = document.getElementById("chartStudios");
    const ml = 34, mr = 20, mt = 18, mb = 24, w = 540 - ml - mr, h = 360 - mt - mb;
    const xs = D.studios.map(s=>s.x), ys = D.studios.map(s=>s.y);
    const minX = Math.min(...xs)-0.12, maxX = Math.max(...xs)+0.12;
    const minY = Math.min(...ys)-0.12, maxY = Math.max(...ys)+0.12;
    const sx = x => ml + ((x-minX)/(maxX-minX))*w;
    const sy = y => mt + h - ((y-minY)/(maxY-minY))*h;
    svg.appendChild(el("line", {{x1:ml, y1:sy(0), x2:ml+w, y2:sy(0), stroke:"#2a2f3a", "stroke-dasharray":"3,3"}}));
    svg.appendChild(el("line", {{x1:sx(0), y1:mt, x2:sx(0), y2:mt+h, stroke:"#2a2f3a", "stroke-dasharray":"3,3"}}));
    D.studios.forEach(s => {{
      const cx = sx(s.x), cy = sy(s.y), r = 4 + Math.sqrt(s.n_games)*2.4;
      const col = PAL[s.community % PAL.length];
      const shortName = s.studio.replace(/（.*?）/g, "").slice(0, 12);
      const c = el("circle", {{cx, cy, r, fill:col, opacity:0.85, stroke:"#0f1115", "stroke-width":1.5}});
      bindTip(c, `<b>${{s.studio}}</b><br>作品数: ${{s.n_games}}<br>主导类型: ${{s.label}}`);
      svg.appendChild(c);
      svg.appendChild(el("text", {{x:cx, y:cy-r-4, "text-anchor":"middle", fill:"#cbd5e1", "font-size":10}}, shortName));
    }});
    const pairsEl = document.getElementById("studioPairs");
    D.studio_pairs.slice(0,6).forEach(p => {{
      const div = document.createElement("div");
      div.className = "pair";
      const a = p[0].replace(/（.*?）/g,""), b = p[1].replace(/（.*?）/g,"");
      div.innerHTML = `<span>${{a}} ↔ ${{b}}</span><b>${{(p[2]*100).toFixed(1)}}%</b>`;
      pairsEl.appendChild(div);
    }});
  }})();

  // 5. PCA Clusters
  (function(){{
    const svg = document.getElementById("chartPCA");
    const pills = document.getElementById("clusterPills");
    const info = document.getElementById("clusterInfo");
    const profiles = D.cluster_meta.profiles;
    let selected = null;
    const ml = 28, mr = 18, mt = 18, mb = 22, w = 540 - ml - mr, h = 340 - mt - mb;
    const xs = D.games_pca.map(g=>g.x), ys = D.games_pca.map(g=>g.y);
    const minX = Math.min(...xs)-0.4, maxX = Math.max(...xs)+0.4;
    const minY = Math.min(...ys)-0.4, maxY = Math.max(...ys)+0.4;
    const sx = x => ml + ((x-minX)/(maxX-minX))*w;
    const sy = y => mt + h - ((y-minY)/(maxY-minY))*h;

    const allBtn = document.createElement("button");
    allBtn.type = "button";
    allBtn.className = "pill on";
    allBtn.textContent = "全部簇";
    allBtn.onclick = () => {{ selected = null; updatePills(); draw(); }};
    pills.appendChild(allBtn);

    profiles.forEach(p => {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "pill";
      const col = PAL[p.cluster % PAL.length];
      btn.innerHTML = `<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${{col}};margin-right:4px"></span>簇${{p.cluster}} (${{p.size}})`;
      btn.onclick = () => {{ selected = (selected === p.cluster) ? null : p.cluster; updatePills(); draw(); }};
      pills.appendChild(btn);
    }});

    function updatePills(){{
      const btns = pills.querySelectorAll(".pill");
      btns[0].classList.toggle("on", selected === null);
      profiles.forEach((p, idx) => btns[idx+1].classList.toggle("on", selected === p.cluster));
      if (selected === null) {{
        info.textContent = "点击上方聚类编号可查看该簇统计（样本数、GOTY 命中率、均分与代表作）。";
      }} else {{
        const p = profiles.find(x => x.cluster === selected);
        info.innerHTML = `<b>簇 ${{p.cluster}}</b>：共 ${{p.size}} 款游戏 · GOTY ${{p.goty}} 款（命中率 ${{(p.goty_rate*100).toFixed(1)}}%）· 均分 ${{p.avg_rating}} · 代表作：${{p.top_games.slice(0,4).join("、")}}`;
      }}
    }}

    function draw(){{
      svg.innerHTML = "";
      svg.appendChild(el("line", {{x1:ml, y1:sy(0), x2:ml+w, y2:sy(0), stroke:"#232834"}}));
      svg.appendChild(el("line", {{x1:sx(0), y1:mt, x2:sx(0), y2:mt+h, stroke:"#232834"}}));
      D.games_pca.forEach(g => {{
        const cx = sx(g.x), cy = sy(g.y), col = PAL[g.cluster % PAL.length];
        const dim = selected !== null && g.cluster !== selected;
        const op = dim ? 0.14 : (g.is_goty ? 1 : 0.78);
        let node;
        if (g.is_goty) {{
          node = el("text", {{x:cx, y:cy+5, "text-anchor":"middle", fill:col, stroke:"#f5b301", "stroke-width":0.8, "font-size":15, opacity:op}}, "★");
        }} else {{
          node = el("circle", {{cx, cy, r:4.2, fill:col, opacity:op}});
        }}
        bindTip(node, `<b>${{g.title}}</b>${{g.is_goty?" ★ GOTY":""}}<br>${{g.studio}} (${{g.year||"-"}})<br>评分: ${{g.rating||"—"}} · 簇 ${{g.cluster}}`);
        svg.appendChild(node);
      }});
    }}
    draw();
  }})();

  // 6. Affinity Bars
  function drawAff(svgId, rows, titleKey, subKey, titleText){{
    const svg = document.getElementById(svgId);
    const ml = 152, mr = 46, mt = 24, rh = 25, w = 520 - ml - mr;
    svg.appendChild(el("text", {{x:ml, y:14, fill:"#cbd5e1", "font-size":12, "font-weight":600}}, titleText));
    const maxV = Math.max(...rows.map(r => r.affinity));
    rows.forEach((r, i) => {{
      const y = mt + i * rh;
      const lbl = r[titleKey].replace(/（.*?）/g,"");
      svg.appendChild(el("text", {{x:ml-8, y:y+15, "text-anchor":"end", fill:"#cbd5e1", "font-size":11}}, lbl));
      const bw = (r.affinity / maxV) * w;
      const bar = el("rect", {{x:ml, y:y+4, width:Math.max(2,bw), height:14, rx:3, fill:"#a855f7", opacity:0.88}});
      bindTip(bar, `<b>${{r[titleKey]}}</b>${{subKey?"<br>"+r[subKey]:""}}<br>亲和度: ${{(r.affinity*1000).toFixed(2)}}‰`);
      svg.appendChild(bar);
      svg.appendChild(el("text", {{x:ml+bw+5, y:y+15, fill:"#9aa3b2", "font-size":10}}, (r.affinity*1000).toFixed(2)+"‰"));
    }});
  }}
  drawAff("chartAffGames", D.affinity.top_games, "title_zh", "studio", "非 GOTY 作品亲和度 Top 10");
  drawAff("chartAffStudios", D.affinity.top_studios, "studio", null, "开发商整体亲和度 Top 10");
}})();
</script>
</body>
</html>
"""


def main():
    payload = load_payload()
    out = render(payload)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(out)
    print(
        "site/insights.html written, bytes:",
        len(out.encode("utf-8")),
        "| factors:",
        len(payload["factors"]),
        "| games_pca:",
        len(payload["games_pca"]),
    )


if __name__ == "__main__":
    main()
