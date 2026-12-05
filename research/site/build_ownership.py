"""Build docs/ownership.html (04 Ownership Empire explorer + "Who Owns Your Makeup Bag?") and docs/data/ownership.json.

Shares are of Sephora US product listings in March 2023, not of sales. P6 (90% verified) is not passed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/site"))
from build_dupe_network_pages import HEAD, TAIL  # noqa: E402

BUCKET = [("own", "Owned or controlled"), ("lic", "Licence"), ("min", "Minority stake"), ("typ", "Group known, relationship unresolved"),
          ("oth", "Other relationship"), ("unr", "Not verified")]


def bucket(r):
    t = r.relationship_type
    if t in ("controlling ownership", "full ownership"):
        return "own"
    if t == "licensing arrangement":
        return "lic"
    if t in ("minority investment", "joint venture"):
        return "min"
    if t == "unresolved ownership" and isinstance(r.operating_group, str):
        return "typ"
    if t == "unresolved ownership":
        return "unr"
    return "oth"


def main():
    con = duckdb.connect(str(ROOT / "data/processed/gloss_margin.duckdb"), read_only=True)
    o = con.execute("SELECT * FROM ownership_history WHERE valid_at_snapshot").df()
    p = con.execute("SELECT product_id, brand_name, product_name, primary_category FROM products").df()
    con.close()
    src = pd.read_csv(ROOT / "data/reference/sources.csv").set_index("source_id")
    oc = json.load(open(ROOT / "outputs/audit/ownership_coverage.json"))
    n = p.brand_name.value_counts()
    o["b"] = o.apply(bucket, axis=1)
    o["listings"] = o.brand_name.map(n).fillna(0).astype(int)
    tot = len(p)
    share = {k: round(o.loc[o.b == k, "listings"].sum() / tot, 4) for k, _ in BUCKET}
    v1_typed = o[o.b.isin(["own", "lic", "oth"]) & o.evidence_level.eq("V1")].listings.sum() / tot
    v2 = o[o.b.isin(["own", "lic"]) & o.evidence_level.eq("V2")].listings.sum() / tot
    grp = o[o.operating_group.notna()].listings.sum() / tot

    def srcs(s):
        out = []
        for sid in str(s).split(";"):
            if sid in src.index:
                r = src.loc[sid]
                out.append([str(r.title), str(r.url)])
        return out
    brands = [{"n": r.brand_name, "g": r.operating_group if isinstance(r.operating_group, str) else None, "b": r.b,
               "t": r.relationship_type, "e": r.evidence_level, "v": r.verification_status, "l": int(r.listings),
               "pct": None if pd.isna(r.ownership_percentage_where_disclosed) else float(r.ownership_percentage_where_disclosed),
               "q": r.evidence_quote if isinstance(r.evidence_quote, str) else None, "note": r.notes if isinstance(r.notes, str) else None,
               "s": srcs(r.source_id) if isinstance(r.source_id, str) else []} for r in o.sort_values("listings", ascending=False).itertuples()]
    prods = [[r.brand_name, r.product_name, r.primary_category] for r in p.itertuples()]
    (ROOT / "docs/data/ownership.json").write_text(json.dumps({"brands": brands, "products": prods, "share": share, "buckets": BUCKET},
                                                               separators=(",", ":"), ensure_ascii=False))
    groups = (o[o.b.isin(["own", "lic"])].groupby("operating_group").agg(brands=("brand_name", "size"), listings=("listings", "sum"))
              .sort_values("listings", ascending=False))
    grow = "".join(f"<tr><td>{g}</td><td class=n>{r.brands}</td><td class=n>{r.listings:,}</td><td class=n>{r.listings / tot * 100:.1f}%</td></tr>" for g, r in groups.iterrows())
    html = HEAD.replace("__TITLE__", "The Ownership Empire") + f"""
<style>.chip{{display:inline-block;font:600 12.5px Inter,sans-serif;padding:3px 10px;border-radius:12px;border:1.5px solid #F5B8CB;margin-left:8px}}
.bar{{display:flex;height:26px;border-radius:6px;overflow:hidden;gap:2px;margin:12px 0 6px}}.bar span{{display:block;height:100%}}
.bag li{{margin:4px 0}}.bag button{{margin-left:8px}}</style>
<header class="band top"><div class="wrap">
<div class="kick"><a href="index.html">← Gloss Margin</a> · 04 The Ownership Empire <span class="chip">Narrowed scope: check P6 not passed</span></div>
<h1>Who owned the brands on Sephora's shelves in March 2023, where filings say so.</h1>
<p class="lede">Every relationship here is dated to the March 2023 snapshot and backed by a company document. Owned and licensed brands are kept apart, and a brand with no verified owner is shown as "not verified", never as independent.</p>
<div class="stats">
<div><b>{grp * 100:.1f}%</b><span>of listings: operating group known</span></div>
<div><b>{oc['P6_product_weighted_relationship_verified_V1'] * 100:.1f}%</b><span>of listings: relationship verified in a document near the snapshot (P6; target 90%)</span></div>
<div><b>{oc['unresolved_brands']}</b><span>brands ({oc['products_in_unresolved_brands']:,} listings) with ownership not verified</span></div>
</div>
</div></header>

<section class="band"><div class="wrap">
<h2>Why two numbers: 44.7% and 39.1%</h2>
<p>They answer different questions. <b>{grp * 100:.1f}%</b> of listings belong to brands whose operating group is known. Some of those are known only from an official announcement rather than a filing near March 2023 ({v2 * 100:.1f} points), or the group is known but its tie to the brand (ownership, licence or joint venture) is not disclosed ({share['typ'] * 100:.1f} points, for example Fenty Beauty under LVMH or Yves Saint Laurent beauty under L'Oréal). Taking those out leaves <b>{v1_typed * 100:.1f}%</b>: listings where both the owner and the type of relationship are verified in a document near the snapshot. The P6 check asked for 90% on this stricter measure and was not passed, so section 04 makes no claim about market concentration.</p>
<div class="bar" id="obar" role="img" aria-label="Share of listings by ownership status"></div><div class="key" id="okey"></div>
<p class="note">Shares of {tot:,} product listings at Sephora US, not of sales. A brand with many listings counts more.</p>
</div></section>

<section class="band sec" id="bag"><div class="wrap">
<h2>Who owns your makeup bag?</h2>
<p>Add the products or brands you use. The page groups them by who controlled the brand in March 2023, using only the verified records above. Nothing you type leaves your browser.</p>
<div id="mb" class="explorer"><p class="note">Loading…</p></div>
</div></section>

<section class="band sec" id="brands"><div class="wrap">
<h2>Every brand, with its evidence</h2>
<p>Search a brand or a group, filter by status, and open a row to see the source and the quoted evidence.</p>
<div id="ox" class="explorer"><p class="note">Loading…</p></div>
</div></section>

<section class="band sec"><div class="wrap">
<h2>Groups with verified brands</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Operating group</th><th class=n>Brands (owned or licensed)</th><th class=n>Listings</th><th class=n>Share of all listings</th></tr></thead><tbody>{grow}</tbody></table></div>
<p class="note">Owned and licensed brands together. Group affiliation alone (relationship unresolved) is not counted here.</p>
<h3 style="margin-top:20px">Terms</h3>
<p><b>Owned or controlled</b>: the group reports the brand as its own in a filing. <b>Licence</b>: the group makes and sells products under another company's brand name, for a fee; it does not own the brand. <b>Minority stake</b>: the group holds part of the brand without control; none was verified for March 2023. <b>Group known, relationship unresolved</b>: the brand appears in a group's reporting, but the filings do not say whether it is owned, licensed or a joint venture. <b>Other relationship</b>: for example, Sephora Favorites, which are multi-brand kits Sephora sells but does not make. <b>Not verified</b>: no official source was found; this says nothing about whether the brand is independent.</p>
</div></section>

<footer class="band"><div class="wrap"><p>Sources: company annual reports and SEC filings listed in Receipts. Script: <code>research/site/build_ownership.py</code>; coverage in <code>outputs/audit/ownership_coverage.json</code>. Gloss Margin · Research by Nahian Ibnat.</p></div></footer>
<script src="assets/ownership.js" defer></script>
""" + TAIL
    (ROOT / "docs/ownership.html").write_text(html)
    print(share, round(grp, 4), round(v1_typed, 4), round(v2, 4))


if __name__ == "__main__":
    main()
