#!/usr/bin/env python3
"""Build site/versus.html（年度对决：历届 GOTY 得主与落选提名）from data/raw/nominees.json.

页面是纯静态自包含的（样式内联、仅一小段原生 JS 用于搜索过滤），
所有内容（含统计洞察）在构建期由数据生成并预渲染进 HTML，搜索引擎与无 JS 爬虫可直接读取。

Run from anywhere:
  python3 src/build_versus.py
"""

import html
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NOMINEES_PATH = os.path.join(ROOT, "data/raw/nominees.json")
GRAPH_PATH = os.path.join(ROOT, "data/graph.json")
OUT_PATH = os.path.join(ROOT, "site/versus.html")
SITE_URL = "https://weirdgiser.site/goty-knowledge-graph/"

MIN_NOMS_FOR_RATE = 3  # 胜率榜 / 陪跑榜的最低提名数门槛，避免 1/1 = 100% 的噪声


def esc(x) -> str:
    return html.escape(str(x), quote=True) if x not in (None, "") else ""


def load():
    with open(NOMINEES_PATH, encoding="utf-8") as f:
        data = json.load(f)
    with open(GRAPH_PATH, encoding="utf-8") as f:
        graph = json.load(f)
    return data, graph


def compute_stats(data: dict) -> dict:
    """纯函数：由提名数据计算全部统计（便于测试，不依赖渲染）。"""
    years = data["years"]
    groups = defaultdict(lambda: {"noms": 0, "wins": 0, "years": []})
    total = 0
    for y in years:
        for n in y["nominees"]:
            g = groups[n["group"]]
            g["noms"] += 1
            g["wins"] += 1 if n["won"] else 0
            g["years"].append(y["year"])
            total += 1
    n_years = len(years)

    def row(name, g):
        return {"group": name, **g, "losses": g["noms"] - g["wins"], "rate": g["wins"] / g["noms"]}

    rows = [row(k, v) for k, v in groups.items()]
    never_won = sorted(
        (r for r in rows if r["wins"] == 0 and r["noms"] >= MIN_NOMS_FOR_RATE),
        key=lambda r: (-r["noms"], r["group"]),
    )
    most_nominated = sorted(rows, key=lambda r: (-r["noms"], -r["wins"], r["group"]))[:10]
    best_rate = sorted(
        (r for r in rows if r["noms"] >= MIN_NOMS_FOR_RATE and r["wins"] > 0),
        key=lambda r: (-r["rate"], -r["wins"], r["group"]),
    )[:6]

    # 同一年里同一厂牌占两席以上（自家人打自家人）
    civil_war = []
    for y in years:
        cnt = defaultdict(list)
        for n in y["nominees"]:
            cnt[n["group"]].append(n)
        for g, items in cnt.items():
            if len(items) >= 2:
                civil_war.append({"year": y["year"], "group": g, "items": items})

    return {
        "n_years": n_years,
        "n_entries": total,
        "n_losers": total - n_years,
        "n_groups": len(groups),
        "rows": sorted(rows, key=lambda r: (-r["noms"], -r["wins"], r["group"])),
        "never_won": never_won,
        "most_nominated": most_nominated,
        "best_rate": best_rate,
        "civil_war": civil_war,
    }


def rating_index(graph: dict) -> dict:
    idx = {}
    for n in graph["nodes"]:
        if n["group"] in ("goty", "game"):
            r = n["raw"]
            if r.get("player_rating") not in (None, ""):
                idx[r["title"].lower()] = r["player_rating"]
    return idx


def render(data: dict, graph: dict) -> str:
    st = compute_stats(data)
    ratings = rating_index(graph)
    years = data["years"]
    meta = data["_meta"]
    y0, y1 = years[0]["year"], years[-1]["year"]

    # ---- 洞察 ----
    def li_never(r):
        ys = "、".join(str(y) for y in r["years"])
        return f"<li><b>{esc(r['group'])}</b> <span class='k'>{r['noms']} 次提名 · 0 次夺冠</span><small>{ys}</small></li>"

    def li_most(r):
        return (
            f"<li><b>{esc(r['group'])}</b> <span class='k'>{r['noms']} 提名 / {r['wins']} 夺冠"
            f"（{r['rate']:.0%}）</span></li>"
        )

    def li_rate(r):
        return (
            f"<li><b>{esc(r['group'])}</b> <span class='k'>{r['wins']}/{r['noms']} = "
            f"{r['rate']:.0%}</span></li>"
        )

    def li_civil(c):
        names = "、".join(
            f"《{esc(i['title_zh'])}》" + ("★" if i["won"] else "") for i in c["items"]
        )
        return f"<li><b>{c['year']}</b> {esc(c['group'])}：{names}</li>"

    insights = f"""
<section class="insights" aria-label="统计洞察">
  <div class="card"><h3>陪跑榜 · 提名多却从未夺冠</h3>
    <p class="note">{MIN_NOMS_FOR_RATE} 次及以上提名、0 次夺冠的厂牌</p>
    <ol>{"".join(li_never(r) for r in st["never_won"])}</ol></div>
  <div class="card"><h3>提名最多的厂牌</h3>
    <ol>{"".join(li_most(r) for r in st["most_nominated"])}</ol></div>
  <div class="card"><h3>夺冠转化率（≥{MIN_NOMS_FOR_RATE} 次提名）</h3>
    <ol>{"".join(li_rate(r) for r in st["best_rate"])}</ol></div>
  <div class="card"><h3>自家人打自家人</h3>
    <p class="note">同一年同一厂牌占两个及以上提名席位（★ = 得主）</p>
    <ul>{"".join(li_civil(c) for c in st["civil_war"])}</ul></div>
</section>"""

    # ---- 年度卡片 ----
    cards = []
    for y in years:
        winner = next(n for n in y["nominees"] if n["won"])
        items = []
        for n in y["nominees"]:
            rating = ratings.get(n["title"].lower())
            rate_html = (
                f"<span class='mc' title='Metacritic'>MC {esc(rating)}</span>" if rating else ""
            )
            cls = "win" if n["won"] else "lose"
            tag = "<span class='tag'>★ 得主</span>" if n["won"] else ""
            zh = n["title_zh"]
            en = n["title"]
            sub = f"<small>{esc(en)}</small>" if zh != en else ""
            items.append(
                f"<li class='{cls}' data-q='{esc((zh + ' ' + en + ' ' + n['studio']).lower())}'>"
                f"<div class='nm'><b>{esc(zh)}</b>{sub}</div>"
                f"<div class='st'>{esc(n['studio'])}{rate_html}{tag}</div></li>"
            )
        losers = len(y["nominees"]) - 1
        cards.append(
            f"<article class='year' id='y{y['year']}'>"
            f"<header><h2>{y['year']}</h2><span class='body'>{esc(y['body'])}</span></header>"
            f"<p class='sum'>《{esc(winner['title_zh'])}》击败了另外 {losers} 部作品。</p>"
            f"<ul>{''.join(items)}</ul>"
            f"<footer><a href='{esc(y['source'])}' target='_blank' rel='noopener noreferrer'>来源</a></footer>"
            f"</article>"
        )

    nav = "".join(f"<a href='#y{y['year']}'>{y['year']}</a>" for y in years)

    # ---- 厂牌总表 ----
    trs = "".join(
        f"<tr><td>{esc(r['group'])}</td><td>{r['noms']}</td><td>{r['wins']}</td>"
        f"<td>{r['losses']}</td><td>{r['rate']:.0%}</td></tr>"
        for r in st["rows"]
        if r["noms"] >= 2
    )
    table = (
        "<section><h2>厂牌战绩总表（≥2 次提名）</h2>"
        "<div class='tw'><table><thead><tr><th>厂牌</th><th>提名</th><th>夺冠</th>"
        f"<th>落选</th><th>夺冠率</th></tr></thead><tbody>{trs}</tbody></table></div></section>"
    )

    desc = (
        f"{y0}–{y1} 年每一届「年度最佳游戏」的得主与全部落选提名：共 {st['n_years']} 届、"
        f"{st['n_entries']} 个提名席位，其中 {st['n_losers']} 部作品陪跑。"
        "看看谁是提名最多却从未夺冠的厂牌。"
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>年度最佳游戏的得主与落选者：{y0}–{y1} 历届提名完整名单 · GOTY 知识图谱</title>
<meta name="description" content="{esc(desc)}"/>
<link rel="canonical" href="{SITE_URL}versus.html"/>
<meta property="og:title" content="年度最佳游戏的得主与落选者（{y0}–{y1}）"/>
<meta property="og:description" content="{esc(desc)}"/>
<meta property="og:type" content="website"/>
<meta property="og:url" content="{SITE_URL}versus.html"/>
<style>
:root{{--bg:#0f1115;--panel:#171a21;--panel2:#1f232c;--line:#2a2f3a;--txt:#e8eaed;--muted:#9aa3b2;--gold:#f5b301}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--txt);line-height:1.55;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}}
a{{color:var(--gold)}}
header.top{{padding:18px 20px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,#171a21,#0f1115)}}
header.top h1{{margin:0;font-size:20px}} header.top h1 .c{{color:var(--gold)}}
.sub{{color:var(--muted);font-size:13px;margin-top:6px;max-width:70ch}}
.chips{{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap}}
.chip{{background:var(--panel2);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:12px;color:var(--muted)}}
.chip b{{color:var(--txt)}}
.back{{display:inline-block;margin-bottom:8px;font-size:13px;text-decoration:none}}
main{{max-width:1180px;margin:0 auto;padding:20px}}
h2{{font-size:17px;margin:28px 0 12px}}
.insights{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.card h3{{margin:0 0 6px;font-size:14px;color:var(--gold)}}
.card .note{{margin:0 0 8px;color:var(--muted);font-size:12px}}
.card ol,.card ul{{margin:0;padding-left:20px;font-size:13px}}
.card li{{margin:5px 0}} .card li small{{display:block;color:var(--muted);font-size:11px}}
.k{{color:var(--muted);font-size:12px;margin-left:4px}}
.tools{{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0;border-bottom:1px solid var(--line);
  display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
.tools input[type=text]{{background:var(--panel2);border:1px solid var(--line);color:var(--txt);
  border-radius:8px;padding:7px 10px;min-width:220px;font-size:13px}}
.tools label{{font-size:13px;color:var(--muted)}}
.nav{{display:flex;gap:6px;flex-wrap:wrap}}
.nav a{{font-size:12px;text-decoration:none;color:var(--muted);border:1px solid var(--line);border-radius:6px;padding:2px 7px}}
.nav a:hover{{border-color:var(--gold);color:var(--txt)}}
.years{{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:14px;margin-top:16px}}
.year{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;scroll-margin-top:70px}}
.year header{{display:flex;align-items:baseline;gap:10px}}
.year h2{{margin:0;font-size:22px;color:var(--gold)}}
.body{{color:var(--muted);font-size:12px}}
.sum{{margin:4px 0 10px;color:var(--muted);font-size:12px}}
.year ul{{list-style:none;margin:0;padding:0}}
.year li{{display:flex;justify-content:space-between;gap:10px;padding:7px 8px;border-radius:8px;margin:3px 0}}
.year li.win{{background:rgba(245,179,1,.12);border:1px solid rgba(245,179,1,.45)}}
.year li.lose{{border:1px solid transparent}}
.year li.hide{{display:none}}
.nm small{{display:block;color:var(--muted);font-size:11px}}
.st{{color:var(--muted);font-size:12px;text-align:right;white-space:nowrap}}
.tag{{display:block;color:var(--gold);font-weight:600}}
.mc{{margin-left:6px;color:var(--txt)}}
.year footer{{margin-top:8px;font-size:11px}}
.tw{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th,td{{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left}}
th{{color:var(--muted);font-weight:500}}
.foot{{margin-top:32px;padding:16px 20px;border-top:1px solid var(--line);color:var(--muted);font-size:12px}}
.foot p{{max-width:90ch;margin:4px 0}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
</style>
</head>
<body>
<header class="top">
  <a class="back" href="./">← 返回知识图谱</a> · <a class="back" href="insights.html">洞察图表 →</a>
  <h1><span class="c">年度最佳游戏</span>的得主与落选者</h1>
  <div class="sub">只看得主，会忘了那一年谁输了。这里列出 {y0}–{y1} 每一届 Game of the Year 的完整提名名单，
  以及由它统计出的「陪跑榜」。2006–2013 年为 Spike VGA / VGX，2014 年起为 The Game Awards。</div>
  <div class="chips">
    <span class="chip"><b>{st["n_years"]}</b> 届</span>
    <span class="chip"><b>{st["n_entries"]}</b> 个提名席位</span>
    <span class="chip"><b>{st["n_losers"]}</b> 部落选作品</span>
    <span class="chip"><b>{st["n_groups"]}</b> 个厂牌</span>
  </div>
</header>
<main>
  <h2>几个数字</h2>
  {insights}

  <h2>逐年名单</h2>
  <div class="tools">
    <input type="text" id="q" placeholder="搜索游戏 / 厂牌（中英文）" aria-label="搜索"/>
    <label><input type="checkbox" id="onlyLose"/> 只看落选作品</label>
    <nav class="nav" aria-label="年份跳转">{nav}</nav>
  </div>
  <div class="years" id="years">
    {"".join(cards)}
  </div>

  {table}
</main>
<div class="foot">
  <p>数据：{esc(meta["method"])}（整理于 {esc(meta["compiled"])}）</p>
  <p>统计口径：{esc(meta["group_rule"])}「夺冠率」= 夺冠次数 ÷ 提名次数；
  样本为每年 4–6 个提名席位，统计结果仅作趣味与参考，不构成严格意义上的统计推断。</p>
  <p>Metacritic 分数仅对已收录进知识图谱的作品显示。
  <a href="./">返回首页</a> · <a href="https://github.com/Coolgiserz/goty-knowledge-graph" target="_blank" rel="noopener noreferrer">GitHub</a></p>
</div>
<script>
(function(){{
  var q=document.getElementById('q'), only=document.getElementById('onlyLose');
  var cards=[].slice.call(document.querySelectorAll('.year'));
  function apply(){{
    var s=q.value.trim().toLowerCase(), lose=only.checked;
    cards.forEach(function(c){{
      var shown=0;
      [].slice.call(c.querySelectorAll('li')).forEach(function(li){{
        var ok=(!s||li.getAttribute('data-q').indexOf(s)>-1)&&(!lose||li.classList.contains('lose'));
        li.classList.toggle('hide',!ok); if(ok) shown++;
      }});
      c.style.display=shown?'':'none';
    }});
  }}
  q.addEventListener('input',apply); only.addEventListener('change',apply);
}})();
</script>
</body>
</html>
"""


def main():
    data, graph = load()
    out = render(data, graph)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(out)
    st = compute_stats(data)
    print(
        "site/versus.html written, bytes:",
        len(out.encode("utf-8")),
        "| years:",
        st["n_years"],
        "| entries:",
        st["n_entries"],
        "| losers:",
        st["n_losers"],
    )


if __name__ == "__main__":
    main()
