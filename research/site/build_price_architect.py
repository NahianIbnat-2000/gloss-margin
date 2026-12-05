"""Build docs/price-architect.html (05 lab) and its data files from outputs/tables. Numbers are read, not typed."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/site"))
from build_dupe_network_pages import HEAD, TAIL  # noqa: E402

T = ROOT / "outputs/tables"
DATA = ROOT / "docs/data"
DL = DATA / "downloads"


def main():
    pa = json.load(open(T / "price_architect.json"))
    ps = json.load(open(T / "price_specs.json"))
    bi = pd.read_csv(T / "brand_price_index.csv")
    DL.mkdir(parents=True, exist_ok=True)
    for f in ["hedonic_coefficients.csv", "price_specs_coefficients.csv", "brand_price_index.csv", "price_variance_by_category.csv"]:
        shutil.copy(T / f, DL / f)
    brands = [[r.brand_name, round(r.price_level_vs_typical, 3), int(r.products), int(r.celebrity), r.group if isinstance(r.group, str) else ""]
              for r in bi.itertuples()]
    (DATA / "price_lab.json").write_text(json.dumps({"specs": ps, "brands": brands, "celebrity": pa["celebrity"]}, separators=(",", ":")))
    coef = {c["term"]: c for c in pa["hedonic"]["coefficients"]}
    s, c, aa = pa["sample"], pa["celebrity"], coef["anti_aging"]
    html = HEAD.replace("__TITLE__", "The Price Architect") + f"""
<style>
.chip{{display:inline-block;font:600 12.5px Inter,sans-serif;padding:3px 10px;border-radius:12px;border:1.5px solid #F5B8CB;margin-left:8px;vertical-align:middle}}
.hypo{{border:2px dashed var(--pink);border-radius:14px;padding:16px 18px;background:var(--card)}}
.hypo .tag{{display:inline-block;font:700 12px Inter,sans-serif;letter-spacing:.05em;color:var(--pink);margin-bottom:6px}}
.big{{font:800 34px/1.1 "Bodoni Moda",Georgia,serif;font-variant-numeric:tabular-nums}}
.dl a{{display:inline-block;margin:4px 10px 4px 0;font-size:14px}}
</style>
<header class="band top"><div class="wrap">
<div class="kick"><a href="index.html">← Gloss Margin</a> · 05 The Price Architect <span class="chip">Associations, not causes</span></div>
<h1>Within a category, most of the gap in price per 100 mL or g lies between brands.</h1>
<p class="lede">A model of listed unit prices for {s['sample_products']:,} Sephora products from {s['brands']} brands, holding category and size fixed. Change the model below and see which results hold.</p>
<div class="stats">
<div><b>{pa['variance']['between_brand_share'] * 100:.0f}%</b><span>of within-category unit price variance lies between brands</span></div>
<div><b>{coef['lsize']['coef']:.2f}</b><span>size elasticity: a 10% larger pack is listed about {abs(coef['lsize']['coef']) * 10:.0f}% cheaper per unit</span></div>
<div><b>+{aa['pct_diff']:.0f}%</b><span>unit price with an "anti-aging" tag (95% CI +{aa['pct_ci'][0]:.0f}% to +{aa['pct_ci'][1]:.0f}%)</span></div>
<div><b>Inconclusive</b><span>celebrity-founded brands: {c['price_level_vs_typical']}× a typical brand, p = {c['permutation_p_two_sided']:.2f}, only {c['founder_groups']} founder groups</span></div>
</div>
</div></header>

<section class="band" id="specs"><div class="wrap">
<h2>Specification explorer</h2>
<p>Pick a result and see it under seven versions of the model. If a result is real in these data, it should not depend on one choice. The first row is the main model; the others were added later as checks (decision D56).</p>
<div id="sx" class="explorer"><p class="note">Loading…</p></div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>All results in one model</h2>
<p>Each row is the difference in unit price linked with a tag, holding category, size and the other tags fixed. Bars are 95% confidence intervals clustered by brand. Grey rows cannot be told apart from zero.</p>
<div id="fx" class="explorer"></div>
</div></section>

<section class="band sec" id="diagnostics"><div class="wrap">
<h2>Diagnostics</h2>
<p>Checks on the main model's leftovers (residuals): what the model does not explain.</p>
<div class="grid2"><div><h3>Residual distribution</h3><div class="chart" id="dh"></div><p class="note" id="dhn"></p></div>
<div><h3>Residuals against a normal curve</h3><div class="chart" id="dq"></div><p class="note">Points on the diagonal would mean normal residuals. The tails bend away: a few products are priced far from the model, which is why the trimmed version is in the explorer.</p></div></div>
<h3 style="margin-top:20px">Overlap between explanatory variables</h3><div id="dv"></div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>How spread out prices are</h2>
<p>Listed price per 100 mL or 100 g in the 16 largest category-unit cells. The bar runs from the 5th to the 95th percentile; the darker part is the middle half; the line is the median. Log scale.</p>
<div class="chart" id="bx"></div>
</div></section>

<section class="band sec" id="brands"><div class="wrap">
<h2>Brand price index</h2>
<p>Each brand's price level relative to a typical brand, after allowing for category and size. 1.00× is typical; 2.00× means twice the unit price of a typical brand for a similar product type and size. Brands with fewer than 5 products are estimated from very little data.</p>
<div id="ix" class="explorer"></div>
</div></section>

<section class="band sec" id="benchmark"><div class="wrap">
<h2>Price benchmark</h2>
<div class="hypo"><span class="tag">MODEL OUTPUT, NOT A FAIR PRICE</span>
<p>What the main model would predict for a product from a typical brand in a chosen category, size and set of tags, with a 95% prediction interval. It describes listed prices in March 2023. It does not say what a product should cost, and it leaves brand out on purpose: brand is most of the story.</p>
<div id="bm"></div></div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>Downloads</h2>
<p class="dl"><a href="data/downloads/hedonic_coefficients.csv" download>Main model coefficients (CSV)</a><a href="data/downloads/price_specs_coefficients.csv" download>All specifications (CSV)</a><a href="data/downloads/brand_price_index.csv" download>Brand price index (CSV)</a><a href="data/downloads/price_variance_by_category.csv" download>Variance by category (CSV)</a></p>
<h3 style="margin-top:18px">What this cannot show</h3>
<p>Why prices differ. Tags are Sephora's highlights, chosen by brands; a tag moving with price does not show it sets the price. Prices are list prices on one date, not what buyers paid. Products of one brand are alike, so standard errors are clustered by brand ({pa['hedonic']['clusters']} clusters); the unclustered version in the explorer shows how much narrower intervals would wrongly look. The celebrity test rests on {c['founder_groups']} founder groups, so it can neither show nor rule out a premium of plausible size.</p>
<p class="note">Model: ln(price per 100) = category-unit effect + b·ln(size) + tags + error (eq. 1 in the report). Script: <code>research/econometrics/price_architect.py</code>, checks in <code>price_specs.py</code>.</p>
</div></section>

<footer class="band"><div class="wrap"><p>Data: Sephora US listings, March 2023 (Kaggle, CC BY 4.0). Gloss Margin · Research by Nahian Ibnat · Not gossip. Econometrics.</p></div></footer>
<script src="assets/price-architect.js" defer></script>
""" + TAIL
    (ROOT / "docs/price-architect.html").write_text(html)
    print("ok")


if __name__ == "__main__":
    main()
