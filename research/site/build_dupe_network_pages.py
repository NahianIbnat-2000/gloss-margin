"""Build docs/dupe-economy.html and docs/beauty-network.html from outputs/tables (EXPLORATORY, D49)."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "outputs/tables"
DB = ROOT / "data/processed/gloss_margin.duckdb"

HEAD = """<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:opsz,wght@6..96,600;6..96,800&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;
--bg:light-dark(#FFF8EF,#151112);--ink:light-dark(#171717,#FFF8EF);--mute:light-dark(#5b5552,#c9bfbb);
--pink:light-dark(#A8183F,#E0607E);--on-pink:light-dark(#FFF8EF,#151112);--berry:#7E1734;--tint:#F5B8CB;--chrome:light-dark(#C7CBD1,#4a4446);
--line:light-dark(#e8ddd2,#3a3133);--card:light-dark(#fffdf9,#1f1919);--grid:light-dark(#eee4da,#2c2426)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}
h1,h2{font-family:"Bodoni Moda",Georgia,serif;font-weight:800;line-height:1.05;text-wrap:balance;margin:0 0 .4em}
h1{font-size:clamp(30px,4.6vw,50px)}h2{font-size:clamp(24px,3.2vw,36px)}
h3{font:600 17px/1.3 Inter,sans-serif;margin:0 0 .4em}
p{max-width:70ch;margin:.5em 0}a{color:var(--pink)}
.band{padding:clamp(28px,4vw,60px) max(5vw,16px)}.wrap{max-width:1240px;margin:0 auto}
.top{background:var(--berry);color:#FFF8EF}.top a{color:#FFF8EF}
.kick{font-size:14px;opacity:.85;margin-bottom:10px}.lede{font-size:18px;max-width:64ch}
.flag{margin-top:22px;border:1.5px dashed #F5B8CB;border-radius:14px;padding:14px 18px;max-width:860px;font-size:15px}
.flag b{display:block;font-size:13px;letter-spacing:.04em;margin-bottom:4px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:24px;max-width:960px}
.stats div{background:rgba(255,248,239,.1);border-radius:14px;padding:12px 16px}
.stats b{display:block;font:800 30px/1.1 "Bodoni Moda",Georgia,serif;font-variant-numeric:tabular-nums}
.stats span{font-size:14px;color:#f3d3dc}
.note{font-size:13px;color:var(--mute)}
.sec{border-top:1px solid var(--line)}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-weight:600;color:var(--mute);font-size:12.5px}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.scroll{overflow-x:auto}
.chart{position:relative;margin-top:12px}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.tip{position:absolute;pointer-events:none;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 11px;font-size:13px;box-shadow:0 4px 18px rgba(0,0,0,.12);opacity:0;transition:opacity .12s;max-width:260px;z-index:5}
.grid2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(20px,3vw,44px);align-items:start}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px;margin-top:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.card h3{margin-bottom:2px}.card .note{margin:0 0 8px}
.ing{display:grid;grid-template-columns:minmax(0,1fr) 92px 4.2em;gap:8px;align-items:center;font-size:13px;margin:5px 0}
.ing .t{position:relative;height:10px;background:var(--grid);border-radius:5px}
.ing .t span{position:absolute;left:0;top:0;bottom:0;border-radius:5px;background:var(--pink)}
.ing .t i{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--ink)}
.ing em{font-style:normal;text-align:right;font-variant-numeric:tabular-nums;color:var(--mute)}
.key{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--mute);margin-top:6px}
.key i{display:inline-block;vertical-align:-1px;margin-right:6px}
.tabs{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.tabs button{font:600 14px Inter,sans-serif;min-height:40px;padding:0 16px;border-radius:20px;border:1.5px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.tabs button[aria-selected=true]{background:var(--pink);border-color:var(--pink);color:var(--on-pink)}
.ctl{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:end;margin:12px 0}
.ctl label.chk{flex-direction:row;align-items:center;gap:8px;color:var(--ink);min-height:42px}.ctl label.chk input{width:18px;height:18px;accent-color:var(--pink)}
details.tbl{margin-top:16px}details.tbl summary{cursor:pointer;font-weight:600;min-height:32px}
.ctl label{display:flex;flex-direction:column;gap:4px;font-size:13.5px;color:var(--mute);flex:1 1 240px}
input[type=search],select{font:15px Inter,sans-serif;min-height:42px;padding:0 12px;border-radius:10px;border:1.5px solid var(--line);background:var(--card);color:var(--ink);width:100%}
input[type=range]{width:100%;accent-color:var(--pink);min-height:28px}
:focus-visible{outline:3px solid var(--pink);outline-offset:2px}
.seg{border:0;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:6px;flex:2 1 420px}.seg legend{font-size:13.5px;color:var(--mute);margin-bottom:4px}
.seg label{flex:0 0 auto;flex-direction:row;color:var(--ink)}.seg input{position:absolute;opacity:0}
.seg span{display:inline-block;padding:8px 14px;border-radius:20px;border:1.5px solid var(--line);background:var(--card);font-size:13.5px;cursor:pointer}
.seg input:checked+span{background:var(--pink);border-color:var(--pink);color:var(--on-pink)}.seg input:focus-visible+span{outline:3px solid var(--pink);outline-offset:2px}
.results{list-style:none;padding:0;margin:0;max-height:260px;overflow:auto;border-radius:10px}.results:not(:empty){border:1px solid var(--line)}
.results button{all:unset;display:block;width:100%;box-sizing:border-box;padding:8px 12px;cursor:pointer;font-size:14px;border-bottom:1px solid var(--line)}
.results button:hover,.results button[aria-current=true]{background:var(--grid)}.results button:focus-visible{outline:3px solid var(--pink);outline-offset:-3px}.results li.note{padding:8px 12px}
.qcard{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--pink);border-radius:12px;padding:12px 16px;margin:14px 0 10px}
.empty{border:1.5px dashed var(--line);border-radius:12px;padding:14px 16px;margin:10px 0}
.lnk{font:600 13px Inter,sans-serif;background:none;border:1.5px solid var(--line);border-radius:16px;padding:5px 12px;color:var(--pink);cursor:pointer;white-space:nowrap}
tr.cmp td{background:var(--card)}.cmpg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.cmpg h4{margin:0 0 4px;font-size:14px}.cmpg ol{margin:0;padding-left:1.4em;font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}.tiles div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 14px}
.tiles b{display:block;font:800 26px/1.1 "Bodoni Moda",Georgia,serif;font-variant-numeric:tabular-nums}.tiles span{font-size:13px;color:var(--mute)}
@media(max-width:700px){.cmpg{grid-template-columns:minmax(0,1fr)}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
footer{font-size:13px;color:var(--mute)}
#themeBtn{position:fixed;right:14px;bottom:14px;z-index:50;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:20px;padding:7px 14px;font:500 13px Inter,sans-serif;cursor:pointer}
@media(max-width:860px){.grid2{grid-template-columns:minmax(0,1fr)}}
@media(max-width:640px){.stack thead{display:none}.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--line)}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:7.5em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7em;margin-inline-start:-7.5em;color:var(--mute);font-size:12.5px}.stack td:empty{display:none}}
</style>
<script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})</script>
</head>
<body>
"""

TAIL = """<button id="themeBtn" aria-label="Switch light or dark">Dark</button>
<script>(()=>{const r=document.documentElement,b=document.getElementById('themeBtn');let t='light';try{t=localStorage.getItem('gm-theme')||'light'}catch(e){}
const set=v=>{r.dataset.theme=v;b.textContent=v==='light'?'Dark':'Light';try{localStorage.setItem('gm-theme',v)}catch(e){}};set(t);b.onclick=()=>set(r.dataset.theme==='light'?'dark':'light')})()</script>
</body>
</html>
"""

FLAG = """<div class="flag"><b>EXPLORATORY</b>The ingredient-name check set before this work began was not passed: 86.7% of sampled
names were matched correctly against a 95% target. No wrong merges turned up in the 300 names checked, but a sample that size cannot rule
them out, and other errors (a missed ingredient, label text read as an ingredient) can raise similarity as well as lower it. Under other
reasonable cleaning choices the number of close pairs moves both up and down, so counts here are estimates, not bounds. A first test of the
similarity measures used AI labels only; no human labels yet. Treat these results as a first look, not a finding.</div>"""

DUPE_DEF = """<p class="note">"Dupe" here means only this: a product from another brand whose <b>disclosed</b> ingredient list is
similar. Labels list names, not amounts, so a match says nothing about performance, safety, or the full formula.</p>"""


def fmt_money(x):
    return f"${x:,.0f}" if x >= 100 else f"${x:,.2f}"


def dupe_page():
    d = json.load(open(T / "dupe_economy.json"))
    m, rc = d["main"], d["robust_common_ingredients_only"]
    pairs = pd.read_csv(T / "dupe_close_pairs.csv")
    con = duckdb.connect(str(DB), read_only=True)
    info = con.execute("""SELECT p.product_id, p.size, pp.listed_price FROM products p JOIN product_prices pp USING(product_id)""").df()
    con.close()
    info = info.drop_duplicates("product_id").set_index("product_id")
    top = pairs[pairs.jaccard >= 0.9].sort_values("ratio", ascending=False).copy()
    rows = []
    for r in top.itertuples():
        ia, ib = info.loc[r.a], info.loc[r.b]
        rows.append(f"<tr><td>{r.harmonised_category_a}</td><td><b>{r.brand_name_a}</b><br>{r.product_name_a}<br><span class=note>{fmt_money(ia.listed_price)} · {ia['size']}</span></td>"
                    f"<td><b>{r.brand_name_b}</b><br>{r.product_name_b}<br><span class=note>{fmt_money(ib.listed_price)} · {ib['size']}</span></td>"
                    f"<td class=n>{r.jaccard * 100:.0f}%</td><td class=n>{r.ratio:.1f}×</td></tr>")
    bins = json.dumps(d["bins"])
    cats = json.dumps(d["by_category"])
    allp = m["all_cross_brand_pairs"]
    ap = d["all_pairs_counts"]
    ed = json.load(open(T / "error_direction.json"))
    lab = {"no_optional": "'May contain' ingredients removed", "no_colourants": "All colourants (CI numbers) removed",
           "unmerged_1_4": "Engine 1.4 name merges undone (engine 1.3 rules)", "raw_strings": "No name matching at all (label text as written)"}
    err_rows = "".join(f"<tr><td>{lab[k]}</td><td>{v['jaccard>=0.7']['pairs']} close pairs instead of {ed['base']['jaccard>=0.7']['pairs']} "
                       f"({v['base_close_pairs_lost']} lost, {v['new_close_pairs']} new); typical gap {v['jaccard>=0.7']['median_ratio']}×</td></tr>"
                       for k, v in ed.items() if k in lab)
    cnts = [v["jaccard>=0.7"]["pairs"] for v in ed.values() if isinstance(v, dict) and "jaccard>=0.7" in v]
    lo, hi = min(cnts), max(cnts)
    html = HEAD.replace("__TITLE__", "The Dupe Economy") + f"""
<header class="band top"><div class="wrap">
<div class="kick"><a href="index.html">← Gloss Margin</a> · 02 The Dupe Economy</div>
<h1>Of {d['cross_brand_pairs_all']:,} same-category pairs of products from different brands, {ap['jaccard>=0.7']} share at least 70% of their disclosed ingredients.</h1>
<p class="lede">Close ingredient-list matches across brands are rare at Sephora. Of the {m['jaccard>=0.7']['pairs']} close pairs whose unit prices can be compared, about one in four still has one product costing at least twice the other per millilitre or gram.</p>
<div class="stats">
<div><b>{ap['jaccard>=0.9']}</b><span>pairs with near-identical disclosed lists (90%+ shared), {m['jaccard>=0.9']['pairs']} of them with comparable prices</span></div>
<div><b>{m['jaccard>=0.7']['share_ratio_ge_2'] * 100:.0f}%</b><span>of the {m['jaccard>=0.7']['pairs']} priced close pairs (70%+) where one costs 2× or more per unit</span></div>
<div><b>{allp['share_ratio_ge_2'] * 100:.0f}%</b><span>of all same-category pairs with a 2× price gap, for comparison</span></div>
</div>
{FLAG}
</div></header>

<section class="band" id="explorer"><div class="wrap">
<h2>Find a product's closest matches</h2>
<p>Search any of the {d['products']:,} products. The list shows the products from other brands in the same category with the most similar disclosed ingredients, under the measure you pick. Below a cut-off you set, the page says there is no suitable match rather than showing a weak one.</p>
{DUPE_DEF}
<div id="dx" class="explorer" data-pid="{top.iloc[0].a}" aria-live="polite"><p class="note">Loading product data…</p></div>
</div></section>

<section class="band sec" id="thresholds"><div class="wrap">
<h2>Move the cut-off</h2>
<p>How many pairs count as "close" depends on where the line is drawn. Slide it to see how the count and the price gaps change. Two counts are shown because only some pairs have unit prices that can be compared.</p>
<div id="tx" class="explorer"><p class="note">Loading…</p></div>
</div></section>

<section class="band sec" id="inspector"><div class="wrap">
<h2>Ingredient inspector</h2>
<p>Every ingredient name on a label is mapped to one standard name before lists are compared. Search a name to see what it was mapped to, by which rule, how sure the rule is, and how many products use it. Most mappings have not been checked by hand; the status column says which.</p>
<div id="ix" class="explorer"><p class="note">Loading…</p></div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>More shared ingredients, smaller price gaps</h2>
<p>Each bar is a group of product pairs from different brands in the same category, sorted by how many ingredients they share. The bar shows the typical price gap per unit: 1× means the same price. Pairs that share more ingredients are closer in price, but even near-identical lists sit around 1.6×.</p>
<div class="chart" id="binChart"></div>
<div class="key"><span><i style="width:12px;height:12px;border-radius:3px;background:var(--pink)"></i>Median price gap</span><span><i style="width:2px;height:12px;background:var(--ink)"></i>Middle half of pairs</span></div>
<p class="note">Price gap: higher unit price divided by lower, both per 100 mL or per 100 g. {d['cross_brand_pairs_with_comparable_unit_price']:,} pairs with comparable units. Ingredient overlap: share of all ingredients in either product that appear in both (Jaccard). Rank correlation between overlap and the log price gap: {d['spearman_jaccard_vs_log_ratio']}. This is an association; it does not show that ingredients set prices.</p>
</div></section>

<section class="band sec"><div class="wrap grid2">
<div>
<h2>Where the close matches are</h2>
<p>Close matches cluster in eye and lip makeup: liners, brow pencils, mascara, lipstick. These products have short lists (a median of {d['list_length']['median_close_pairs']:.0f} ingredients against {d['list_length']['median_all']:.0f} overall), built on a few standard bases and pigments, so a high overlap is easier to reach. Skincare, with longer and more varied lists, has almost none.</p>
<div class="chart" id="catChart"></div>
<p class="note">Pairs sharing at least 70% of ingredients, by category.</p>
</div>
<div>
<h2>How strict is "close"?</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Shared ingredients</th><th class="n">Pairs</th><th class="n">Typical gap</th><th class="n">Gap 2× or more</th></tr></thead>
<tbody>
<tr><td>50% or more</td><td class="n">{m['jaccard>=0.5']['pairs']}</td><td class="n">{m['jaccard>=0.5']['median_ratio']}×</td><td class="n">{m['jaccard>=0.5']['share_ratio_ge_2'] * 100:.0f}%</td></tr>
<tr><td>70% or more</td><td class="n">{m['jaccard>=0.7']['pairs']}</td><td class="n">{m['jaccard>=0.7']['median_ratio']}×</td><td class="n">{m['jaccard>=0.7']['share_ratio_ge_2'] * 100:.0f}%</td></tr>
<tr><td>90% or more</td><td class="n">{m['jaccard>=0.9']['pairs']}</td><td class="n">{m['jaccard>=0.9']['median_ratio']}×</td><td class="n">{m['jaccard>=0.9']['share_ratio_ge_2'] * 100:.0f}%</td></tr>
<tr><td>All pairs</td><td class="n">{allp['pairs']:,}</td><td class="n">{allp['median_ratio']}×</td><td class="n">{allp['share_ratio_ge_2'] * 100:.0f}%</td></tr>
</tbody></table></div>
<p class="note">Pairs with comparable unit prices only ({d['cross_brand_pairs_with_comparable_unit_price']:,} of {d['cross_brand_pairs_all']:,}). Same-brand pairs and same-brand product families are excluded.</p>
</div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>The near-identical pairs</h2>
<p>These {len(top)} pairs with comparable prices list at least 90% of the same ingredients. In {d['order_of_near_identical_lists']['identical_order']} of them the shared ingredients also appear in exactly the same order. A shared list does not mean a shared formula: labels give names, not amounts, and the same base can be used at different strengths. Nothing here says who makes these products.</p>
<div class="scroll"><table class="stack">
<thead><tr><th>Category</th><th>Product</th><th>Closest match from another brand</th><th class="n">Shared</th><th class="n">Price gap per unit</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="note">Listed US prices and sizes on Sephora.com in March 2023. All {m['jaccard>=0.7']['pairs']} priced pairs at 70% or more are in <code>outputs/tables/dupe_close_pairs.csv</code> in the repository.</p>
</div></section>

<section class="band sec"><div class="wrap">
<h2>Do the results hold?</h2>
<div class="scroll"><table class="stack">
<thead><tr><th>Check</th><th>Result</th></tr></thead>
<tbody>
<tr><td>Only common ingredients (top tenth by use, where name matching was 97.9% right)</td><td>{rc['jaccard>=0.7']['pairs']} close pairs instead of {m['jaccard>=0.7']['pairs']}; {rc['overlap_of_close_pairs_with_main'] * 100:.0f}% of the original close pairs are still found; typical gap {rc['jaccard>=0.7']['median_ratio']}×</td></tr>
<tr><td>A different similarity measure (TF-IDF cosine, which weights rare ingredients more)</td><td>{d['tfidf_cosine_on_close_pairs']['share_ge_0.7'] * 100:.0f}% of close pairs also score 0.7 or more</td></tr>
<tr><td>Same-brand product families not merged first</td><td>{d['robust_families_not_collapsed']['jaccard>=0.7']['pairs']} close pairs, typical gap {d['robust_families_not_collapsed']['jaccard>=0.7']['median_ratio']}×</td></tr>
{err_rows}
</tbody></table></div>
<h3 style="margin-top:22px">What this cannot show</h3>
<p>Whether two products perform the same or are equally safe, whether price differences come from ingredients, packaging, brand or size, or what any company pays to make them. Unit prices are list prices on one date, not sales. Name-matching errors can hide some true matches and create some false ones: under the cleaning choices tested above, the count at 70% ranges from {lo} to {hi}. The counts are estimates, not bounds.</p>
</div></section>

<footer class="band"><div class="wrap">
<p><b>Data.</b> Sephora product listings, March 2023 (Kaggle, CC BY 4.0), {d['products']:,} products in {d['categories']} categories after removing fragrance, sets and same-brand duplicates. Method and tests: <code>research/similarity/dupe_economy.py</code>; decision D49 in the repository's decision log.</p>
<p>Gloss Margin · Research by Nahian Ibnat · Not gossip. Econometrics.</p>
</div></footer>

<script>
{{
const B={bins},C={cats};
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function tipper(el){{const t=document.createElement('div');t.className='tip';el.appendChild(t);return{{show(h,x,y){{t.innerHTML=h;t.style.opacity=1;const w=el.clientWidth;t.style.left=Math.min(Math.max(x+12,0),w-t.offsetWidth)+'px';t.style.top=(y-10)+'px'}},hide(){{t.style.opacity=0}}}}}}
function binChart(){{
 const el=document.getElementById('binChart');el.innerHTML='';const W=el.clientWidth||800,H=Math.min(380,Math.max(260,W*.42)),m={{l:44,r:10,t:14,b:46}};
 const ymax=3.5,y=v=>m.t+(H-m.t-m.b)*(1-(Math.min(v,ymax)-1)/(ymax-1)),bw=(W-m.l-m.r)/B.length;
 let s=`<svg viewBox="0 0 ${{W}} ${{H}}" role="img" aria-label="Median unit price gap by ingredient overlap">`;
 for(const g of [1,1.5,2,2.5,3,3.5]){{s+=`<line x1="${{m.l}}" x2="${{W-m.r}}" y1="${{y(g)}}" y2="${{y(g)}}" stroke="${{css('--grid')}}"/><text x="${{m.l-8}}" y="${{y(g)+4}}" text-anchor="end" font-size="12" fill="${{css('--mute')}}">${{g}}×</text>`}}
 B.forEach((d,i)=>{{const x=m.l+i*bw,cx=x+bw/2,w=Math.max(6,bw*.5);
  s+=`<rect x="${{cx-w/2}}" y="${{y(d.median_ratio)}}" width="${{w}}" height="${{y(1)-y(d.median_ratio)}}" rx="4" fill="${{css('--pink')}}"/>`;
  s+=`<line x1="${{cx}}" x2="${{cx}}" y1="${{y(d.p75)}}" y2="${{y(d.p25)}}" stroke="${{css('--ink')}}" stroke-width="2"/>`;
  const lab=d.bin.replace(/[\\[\\)]/g,'').split(',').map(v=>Math.round(+v*100));
  const narrow=bw<60;if(!narrow||i%2==0)s+=`<text x="${{cx}}" y="${{H-m.b+18}}" text-anchor="middle" font-size="11.5" fill="${{css('--mute')}}">${{narrow?lab[0]+'%+':lab[0]+'–'+Math.min(lab[1],100)+'%'}}</text>`;
  s+=`<rect class="hit" data-i="${{i}}" x="${{x}}" y="${{m.t}}" width="${{bw}}" height="${{H-m.t-m.b}}" fill="transparent"/>`}});
 s+=`<text x="${{(W+m.l)/2}}" y="${{H-6}}" text-anchor="middle" font-size="12.5" fill="${{css('--mute')}}">${{W<520?'Ingredients in common':'Share of ingredients the two products have in common'}}</text></svg>`;
 el.innerHTML=s;const tp=tipper(el);
 el.querySelectorAll('.hit').forEach(r=>{{const d=B[r.dataset.i];r.addEventListener('mousemove',e=>{{const b=el.getBoundingClientRect();tp.show(`<b>${{d.bin.replace(/[\\[\\)]/g,'').split(',').map(v=>Math.round(+v*100)).join('–')}}% shared</b><br>${{d.pairs.toLocaleString()}} pairs<br>Typical gap ${{d.median_ratio}}×<br>Middle half ${{d.p25}}× to ${{d.p75}}×<br>${{Math.round(d.share_ge_2*100)}}% at 2× or more`,e.clientX-b.left,e.clientY-b.top)}});r.addEventListener('mouseleave',tp.hide)}});
}}
function catChart(){{
 const el=document.getElementById('catChart');const mx=Math.max(...C.map(c=>c.pairs));
 el.innerHTML=C.map(c=>`<div style="display:grid;grid-template-columns:8.5em minmax(0,1fr) 2.5em;gap:10px;align-items:center;margin:6px 0;font-size:14px" title="${{c.category}}: ${{c.pairs}} close pairs out of ${{c.all_pairs.toLocaleString()}}; typical gap ${{c.median_ratio}}×"><span>${{c.category}}</span><span style="height:14px;border-radius:0 4px 4px 0;background:var(--pink);width:${{c.pairs/mx*100}}%"></span><b style="text-align:right;font-variant-numeric:tabular-nums">${{c.pairs}}</b></div>`).join('');
}}
const draw=()=>{{binChart();catChart()}};draw();addEventListener('resize',draw);
new MutationObserver(draw).observe(document.documentElement,{{attributes:true,attributeFilter:['data-theme']}});
}}
</script>
<script src="assets/dupe-explorer.js" defer></script>
""" + TAIL
    (ROOT / "docs/dupe-economy.html").write_text(html)


def network_page():
    r = json.load(open(T / "beauty_network.json"))
    bm = r["brand_map"]
    stab = sorted(r["stability"], key=lambda s: -s["mean_pairwise_ARI"])
    rep = [s["category"] for s in stab if s["reported"]]
    clusters = r["clusters"]
    data = json.dumps({"nodes": bm["nodes"], "edges": bm["edges"], "stab": [dict(c=s["category"], a=round(s["mean_pairwise_ARI"], 3), n=s["nodes"], r=s["reported"]) for s in stab],
                       "clusters": clusters, "rep": rep})
    top = ", ".join(f"{t['brand']} ({t['linked_brands']})" for t in bm["top_brands_by_links"][:5])
    html = HEAD.replace("__TITLE__", "The Beauty Network") + f"""
<header class="band top"><div class="wrap">
<div class="kick"><a href="index.html">← Gloss Margin</a> · 03 The Beauty Network</div>
<h1>{bm['brands_linked']} of {bm['brands_total']} brands sell at least one product whose ingredient list is half the same as another brand's.</h1>
<p class="lede">Linking those brands gives a map of overlapping ingredient lists. Inside categories, products also fall into a few ingredient-profile communities, but only three categories have communities stable enough to describe.</p>
<div class="stats">
<div><b>{bm['links']}</b><span>brand-to-brand links from {bm['pairs']} product pairs sharing 50%+ of ingredients</span></div>
<div><b>{bm['largest_component']}</b><span>brands in the largest connected group</span></div>
<div><b>{r['categories_reported']} of {r['categories_tested']}</b><span>categories with communities stable across 10 runs</span></div>
</div>
{FLAG}
</div></header>

<section class="band"><div class="wrap">
<h2>The brand overlap map</h2>
<p>Each dot is a brand; a line joins two brands when they sell products in the same category that share at least half their disclosed ingredients. Thicker lines mean more such pairs. Click a brand for its neighbours, or a line to see the exact product pairs behind it. Raise the sliders to keep only stronger links. The most connected brands are {top}. Brands with many products have more chances to link, so the table also gives links per 10 products.</p>
<p class="note">The ownership colours show who controlled each brand in March 2023 where that is verified from filings. They are there to check one question: do linked brands tend to share an owner? A shared owner is not evidence of a shared maker, and most linked brands have no verified owner in this data.</p>
<div id="bx" class="explorer"><p class="note">Loading network…</p></div>
<p class="note">Layout by a force-directed algorithm with a fixed seed: closeness on the page follows the links, the axes mean nothing. {bm['brands_total'] - bm['brands_linked']} brands have no link and are not drawn.</p>
</div></section>

<section class="band sec"><div class="wrap">
<h2>Inside one category: product neighbourhoods</h2>
<p>Pick a category to see every product linked to its ten closest products by ingredients. Communities are coloured only where they pass the stability bar; elsewhere the page says so and shows the links alone.</p>
<div id="px" class="explorer"><p class="note">Loading…</p></div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>Ingredient-profile communities inside a category</h2>
<p>For each category, every product is linked to its ten closest products by ingredients, and a clustering method (Leiden) splits the network into groups. A group is described only if the split comes out nearly the same in ten runs with different random seeds (average agreement, ARI, of 0.8 or more; rule set in advance). {r['categories_reported']} categories pass: {', '.join(rep)}.</p>
<div class="tabs" role="tablist" id="tabs"></div>
<div class="cards" id="cards"></div>
<div class="key"><span><i style="width:16px;height:10px;border-radius:5px;background:var(--pink)"></i>Share of products in the group with this ingredient</span><span><i style="width:2px;height:12px;background:var(--ink)"></i>Share in the whole category</span></div>
<p class="note">Defining ingredients: the five with the largest difference between the group and its category. Groups under 5 products are not shown.</p>
</div></section>

<section class="band sec"><div class="wrap grid2">
<div>
<h2>Why most categories are left out</h2>
<p>In skincare categories such as serums and moisturisers, the groups change from run to run. That means there is no clear set of ingredient-profile communities there, or the data cannot show one. Either way, describing them would be reading patterns into noise.</p>
<p class="note">Agreement between runs (ARI): 1 means identical groups in every run, 0 means no more alike than chance.</p>
</div>
<div class="chart" id="stab"></div>
</div></section>

<footer class="band"><div class="wrap">
<p><b>Data.</b> Sephora product listings, March 2023 (Kaggle, CC BY 4.0); same-brand product families merged first. Method and tests: <code>research/networks/beauty_network.py</code>; decision D49.</p>
<p>Gloss Margin · Research by Nahian Ibnat · Not gossip. Econometrics.</p>
</div></footer>

<script>
{{
const D={data};
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function tipper(el){{const t=document.createElement('div');t.className='tip';el.appendChild(t);return{{show(h,x,y){{t.innerHTML=h;t.style.opacity=1;const w=el.clientWidth;t.style.left=Math.min(Math.max(x+12,0),w-t.offsetWidth)+'px';t.style.top=(y-10)+'px'}},hide(){{t.style.opacity=0}}}}}}
const adj={{}};D.edges.forEach(e=>{{(adj[e.u]=adj[e.u]||[]).push([e.v,e.w]);(adj[e.v]=adj[e.v]||[]).push([e.u,e.w])}});
function map(){{
 const el=document.getElementById('map');el.innerHTML='';const W=el.clientWidth||900,H=Math.min(640,Math.max(380,W*.62)),p=26;
 const X=n=>p+n.x*(W-2*p),Y=n=>p+n.y*(H-2*p),N={{}};D.nodes.forEach(n=>N[n.name]=n);
 let s=`<svg viewBox="0 0 ${{W}} ${{H}}" role="img" aria-label="Network of brands linked by shared ingredient lists">`;
 D.edges.forEach(e=>{{s+=`<line class="e" data-u="${{e.u}}" data-v="${{e.v}}" x1="${{X(N[e.u])}}" y1="${{Y(N[e.u])}}" x2="${{X(N[e.v])}}" y2="${{Y(N[e.v])}}" stroke="${{css('--chrome')}}" stroke-width="${{Math.min(1+e.w*.8,5)}}" stroke-linecap="round"/>`}});
 D.nodes.forEach(n=>{{const r=3.5+Math.sqrt(n.degree)*1.9;s+=`<circle class="n" data-n="${{n.name}}" cx="${{X(n)}}" cy="${{Y(n)}}" r="${{r}}" fill="${{css('--pink')}}" stroke="${{css('--bg')}}" stroke-width="2"/>`;
}});
 const boxes=[];if(W>520)[...D.nodes].sort((a,b)=>b.degree-a.degree).slice(0,12).forEach(n=>{{const r=3.5+Math.sqrt(n.degree)*1.9,w=n.name.length*6.6,h=14,x=X(n)-w/2,y=Y(n)-r-5-h+3;
  if(boxes.some(b=>x<b[0]+b[2]+4&&b[0]<x+w+4&&y<b[1]+b[3]+2&&b[1]<y+h+2))return;boxes.push([x,y,w,h]);
  s+=`<text x="${{X(n)}}" y="${{Y(n)-r-5}}" text-anchor="middle" font-size="11.5" font-weight="600" fill="${{css('--ink')}}" paint-order="stroke" stroke="${{css('--bg')}}" stroke-width="3.5" stroke-linejoin="round">${{n.name}}</text>`}});
 s+='</svg>';el.innerHTML=s;const tp=tipper(el),svg=el.querySelector('svg');
 const reset=()=>{{svg.querySelectorAll('.e').forEach(l=>{{l.style.opacity=1;l.setAttribute('stroke',css('--chrome'))}});svg.querySelectorAll('.n').forEach(c=>c.style.opacity=1);tp.hide()}};
 svg.querySelectorAll('.n').forEach(c=>{{const f=e=>{{const nm=c.dataset.n,nb=new Set((adj[nm]||[]).map(x=>x[0]));
  svg.querySelectorAll('.n').forEach(o=>o.style.opacity=(o.dataset.n===nm||nb.has(o.dataset.n))?1:.18);
  svg.querySelectorAll('.e').forEach(l=>{{const on=l.dataset.u===nm||l.dataset.v===nm;l.style.opacity=on?1:.12;l.setAttribute('stroke',on?css('--ink'):css('--chrome'))}});
  const list=(adj[nm]||[]).sort((a,b)=>b[1]-a[1]).slice(0,6).map(x=>`${{x[0]}} (${{x[1]}})`).join('<br>');const b=el.getBoundingClientRect(),pt=e.touches?e.touches[0]:e;
  tp.show(`<b>${{nm}}</b><br>${{N[nm].degree}} linked brands, ${{N[nm].pairs}} product pairs<br><span class=note>${{list}}</span>`,pt.clientX-b.left,pt.clientY-b.top)}};
  c.addEventListener('mousemove',f);c.addEventListener('touchstart',f,{{passive:true}});c.addEventListener('mouseleave',reset)}});
}}
function stab(){{
 const el=document.getElementById('stab');const W=el.clientWidth||500,rh=22,m={{l:170,r:16,t:22,b:28}},H=m.t+m.b+rh*D.stab.length;
 const x=v=>m.l+(W-m.l-m.r)*Math.max(0,v-.4)/.6;
 let s=`<svg viewBox="0 0 ${{W}} ${{H}}" role="img" aria-label="Run-to-run agreement of clusters by category">`;
 for(const g of [.4,.6,.8,1]){{s+=`<line x1="${{x(g)}}" x2="${{x(g)}}" y1="${{m.t}}" y2="${{H-m.b}}" stroke="${{g==.8?css('--ink'):css('--grid')}}" ${{g==.8?'stroke-dasharray="4 3"':''}}/><text x="${{x(g)}}" y="${{H-8}}" text-anchor="middle" font-size="12" fill="${{css('--mute')}}">${{g}}</text>`}}
 s+=`<text x="${{x(.8)+4}}" y="${{m.t-8}}" font-size="12" fill="${{css('--ink')}}">0.8 bar</text>`;
 D.stab.forEach((d,i)=>{{const y=m.t+i*rh+rh/2;s+=`<text x="${{m.l-10}}" y="${{y+4}}" text-anchor="end" font-size="12.5" fill="${{d.r?css('--ink'):css('--mute')}}" font-weight="${{d.r?600:400}}">${{d.c}}</text><line x1="${{x(.4)}}" x2="${{x(d.a)}}" y1="${{y}}" y2="${{y}}" stroke="${{css('--grid')}}" stroke-width="2"/><circle cx="${{x(d.a)}}" cy="${{y}}" r="${{d.r?6:4.5}}" fill="${{d.r?css('--pink'):css('--bg')}}" stroke="${{d.r?css('--bg'):css('--mute')}}" stroke-width="2"><title>${{d.c}}: ARI ${{d.a}}, ${{d.n}} products</title></circle>`}});
 el.innerHTML=s+'</svg>';
}}
let cur=D.rep[0];
function cards(){{
 document.getElementById('tabs').innerHTML=D.rep.map(c=>`<button role="tab" aria-selected="${{c===cur}}" data-c="${{c}}">${{c}}</button>`).join('');
 document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{{cur=b.dataset.c;cards()}});
 document.getElementById('cards').innerHTML=D.clusters.filter(c=>c.category===cur).sort((a,b)=>b.products-a.products).map((c,i)=>`<div class="card"><h3>Group ${{i+1}}</h3><p class="note">${{c.products}} products from ${{c.brands}} brands, including ${{c.top_brands.slice(0,3).join(', ')}}</p>`+
  c.defining_ingredients.map(g=>`<div class="ing"><span>${{g.name}}</span><span class="t" title="${{Math.round(g.share_in_cluster*100)}}% in group, ${{Math.round(g.share_in_category*100)}}% in category"><span style="width:${{g.share_in_cluster*100}}%"></span><i style="left:calc(${{g.share_in_category*100}}% - 1px)"></i></span><em>${{Math.round(g.share_in_cluster*100)}}% / ${{Math.round(g.share_in_category*100)}}%</em></div>`).join('')+'</div>').join('');
}}
const draw=()=>{{stab();cards()}};draw();addEventListener('resize',stab);
new MutationObserver(stab).observe(document.documentElement,{{attributes:true,attributeFilter:['data-theme']}});
}}
</script>
<script src="assets/network-explorer.js" defer></script>
""" + TAIL
    (ROOT / "docs/beauty-network.html").write_text(html)


if __name__ == "__main__":
    dupe_page()
    network_page()
    print("ok")
