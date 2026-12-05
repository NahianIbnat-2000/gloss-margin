"""05 The Price Architect: how listed unit prices vary within categories, and which observable features they move with.

Associations only. One cross-section (Sephora US, March 2023). Shares are of product listings, not sales.

Sample (D40): comparable category, one parsed metric size, not a set/mini, not a duplicate observation.
Ingredients are NOT required (no dependence on P5). Fragrance stays in (D06): every model has category fixed effects.

(1) Variance decomposition of log unit price within category: total = between-brand + within-brand.
(2) Hedonic model:  ln p_i = a_c(i) + b ln size_i + X_i g + e_i,  SEs clustered by brand.            (eq. 1)
(3) Brand price index: brand fixed effects from ln p_i = a_c + b ln size_i + d_brand + e_i,
    centred on the product-weighted mean; exp(d) is the price level relative to a typical brand.      (eq. 2)
(4) Celebrity-founded brands: their mean brand index compared with every possible draw of the same
    number of founder groups from all brands (permutation, 20,000 draws). Few treated clusters
    (9 founder groups) make cluster-robust t-tests unreliable, so the permutation result is primary.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/tables"; OUT.mkdir(parents=True, exist_ok=True)
CLAIMS = {"Vegan": "vegan", "Cruelty-Free": "cruelty_free", "Clean at Sephora": "clean_sephora",
          "Clean + Planet Positive": "planet_positive", "Without Parabens": "no_parabens",
          "Fragrance Free": "fragrance_free", "Hyaluronic Acid": "hyaluronic", "Vitamin C": "vitamin_c",
          "Good for: Anti-Aging": "anti_aging"}


def load() -> pd.DataFrame:
    con = duckdb.connect(str(ROOT / "data/processed/gloss_margin.duckdb"), read_only=True)
    d = con.execute("""
        SELECT p.product_id, p.brand_id, p.brand_name, p.harmonised_category AS cat, p.primary_category,
               p.size_qty, p.size_unit, p.online_only, p.sephora_exclusive, p.limited_edition, p.new,
               p.rating, p.reviews, pp.listed_price, pp.unit_price_per_100, b.founder_classification, b.founder_group_id,
               o.operating_group, o.relationship_type
        FROM products p JOIN product_prices pp USING(product_id) JOIN brands b USING(brand_id)
        LEFT JOIN ownership_history o ON o.brand_name = p.brand_name AND o.valid_at_snapshot
        WHERE p.comparable_category AND p.size_status='parsed' AND NOT p.set_or_mini AND NOT p.duplicate_observation
              AND pp.listed_price > 0""").df()
    con.close()
    raw = pd.read_csv(ROOT / "data/raw/product_info.csv", usecols=["product_id", "highlights"])
    hl = raw.set_index("product_id").highlights.map(lambda x: set(ast.literal_eval(x)) if isinstance(x, str) else None)
    d["highlights_missing"] = d.product_id.map(hl).isna().astype(int)
    for k, v in CLAIMS.items():
        d[v] = d.product_id.map(lambda pid: int(hl.get(pid) is not None and k in hl.get(pid)))
    d["lp"] = np.log(d.unit_price_per_100)
    d["lsize"] = np.log(d.size_qty)
    d["cat_unit"] = d.cat + " | " + d.size_unit
    d["group_verified"] = d.operating_group.notna().astype(int)
    d["celebrity"] = d.founder_classification.eq("celebrity-primary").astype(int)
    for c in ["online_only", "sephora_exclusive", "limited_edition", "new"]:
        d[c] = d[c].astype(int)
    # categories with at least 30 products and 5 brands, so fixed effects are estimated from real variation
    g = d.groupby("cat_unit").agg(n=("product_id", "size"), b=("brand_id", "nunique"))
    keep = g[(g.n >= 30) & (g.b >= 5)].index
    return d[d.cat_unit.isin(keep)].reset_index(drop=True)


def variance_decomposition(d):
    d = d.copy()
    d["dev"] = d.lp - d.groupby("cat_unit").lp.transform("mean")
    d["bmean"] = d.groupby(["cat_unit", "brand_id"]).dev.transform("mean")
    tot = (d.dev ** 2).sum()
    between = (d.bmean ** 2).sum()
    per_cat = []
    for c, g in d.groupby("cat_unit"):
        t = (g.dev ** 2).sum()
        b = (g.bmean ** 2).sum()
        per_cat.append(dict(category=c, products=len(g), brands=g.brand_id.nunique(),
                            sd_log_price=round(float(g.lp.std()), 3), between_brand_share=round(float(b / t), 3) if t > 0 else None))
    return dict(total_within_category_variance=round(float(tot / len(d)), 4),
                between_brand_share=round(float(between / tot), 4)), pd.DataFrame(per_cat).sort_values("products", ascending=False)


def hedonic(d):
    x = " + ".join(["lsize", *CLAIMS.values(), "highlights_missing", "online_only", "sephora_exclusive",
                    "limited_edition", "new", "group_verified", "celebrity"])
    m = smf.ols(f"lp ~ C(cat_unit) + {x}", data=d).fit(cov_type="cluster", cov_kwds={"groups": d.brand_id})
    rows = []
    for v in ["lsize", *CLAIMS.values(), "highlights_missing", "online_only", "sephora_exclusive", "limited_edition",
              "new", "group_verified", "celebrity"]:
        b, se = m.params[v], m.bse[v]
        lo, hi = m.conf_int().loc[v]
        rows.append(dict(term=v, coef=round(b, 4), se=round(se, 4), ci_low=round(lo, 4), ci_high=round(hi, 4),
                         pct_diff=None if v == "lsize" else round((np.exp(b) - 1) * 100, 1),
                         pct_ci=None if v == "lsize" else [round((np.exp(lo) - 1) * 100, 1), round((np.exp(hi) - 1) * 100, 1)]))
    return m, pd.DataFrame(rows)


def brand_index(d):
    m = smf.ols("lp ~ C(cat_unit) + lsize + C(brand_id)", data=d).fit()
    fe = {k.split("[T.")[1].rstrip("]"): v for k, v in m.params.items() if k.startswith("C(brand_id)")}
    base = sorted(d.brand_id.astype(str).unique())[0]
    fe[base] = 0.0
    bi = pd.DataFrame({"brand_id": list(fe), "fe": list(fe.values())})
    bi["brand_id"] = bi.brand_id.astype(d.brand_id.dtype)
    cnt = d.groupby("brand_id").agg(products=("product_id", "size"), brand_name=("brand_name", "first"),
                                    celebrity=("celebrity", "max"), founder_group_id=("founder_group_id", "first"),
                                    group=("operating_group", "first"))
    bi = bi.merge(cnt, on="brand_id")
    bi["fe"] -= np.average(bi.fe, weights=bi.products)
    bi["price_level_vs_typical"] = np.exp(bi.fe)
    bi["percentile"] = bi.fe.rank(pct=True)
    # round so the file is identical across machines (last-digit floating point noise otherwise changes every row)
    bi[["fe", "price_level_vs_typical", "percentile"]] = bi[["fe", "price_level_vs_typical", "percentile"]].round(6)
    return bi.sort_values(["fe", "brand_name"], ascending=[False, True]).reset_index(drop=True), m


def celebrity_permutation(bi, draws=20000, seed=20261202):
    """Treated unit = founder group (Fenty Beauty + Fenty Skin = one); mean of group-average brand index.
    Null distribution: random draws of the same number of 'groups' from all non-celebrity brands' indices."""
    cel = bi[bi.celebrity == 1].groupby("founder_group_id").fe.mean()
    pool = bi[bi.celebrity == 0].fe.values
    k = len(cel)
    rng = np.random.default_rng(seed)
    null = np.array([rng.choice(pool, k, replace=False).mean() for _ in range(draws)])
    obs = cel.mean()
    p_two = float((np.abs(null - pool.mean()) >= abs(obs - pool.mean())).mean())
    loo = {g: float(cel.drop(g).mean()) for g in cel.index}
    return dict(founder_groups=int(k), brands=int((bi.celebrity == 1).sum()),
                mean_index_celebrity=round(float(obs), 4), price_level_vs_typical=round(float(np.exp(obs)), 3),
                mean_index_other_brands=round(float(pool.mean()), 4),
                permutation_p_two_sided=round(p_two, 4), draws=draws,
                leave_one_group_out_range=[round(float(np.exp(min(loo.values()))), 3), round(float(np.exp(max(loo.values()))), 3)])


def main():
    d = load()
    summary = dict(sample_products=len(d), brands=int(d.brand_id.nunique()), categories=int(d.cat_unit.nunique()),
                   celebrity_products=int(d.celebrity.sum()), celebrity_brands=int(d[d.celebrity == 1].brand_id.nunique()),
                   P8_threshold_3000_met=bool(len(d) >= 3000))
    vd, vd_cat = variance_decomposition(d)
    m, coefs = hedonic(d)
    bi, mfe = brand_index(d)
    perm = celebrity_permutation(bi)
    res = dict(note="Associations only; listed prices, one snapshot; shares of listings not sales.", sample=summary,
               variance=vd, hedonic=dict(n=int(m.nobs), r2=round(m.rsquared, 3), clusters=int(d.brand_id.nunique()),
                                         coefficients=coefs.to_dict(orient="records")),
               brand_fe_model=dict(r2=round(mfe.rsquared, 3)), celebrity=perm)
    (OUT / "price_architect.json").write_text(json.dumps(res, indent=2, default=float))
    vd_cat.to_csv(OUT / "price_variance_by_category.csv", index=False)
    bi.to_csv(OUT / "brand_price_index.csv", index=False)
    coefs.to_csv(OUT / "hedonic_coefficients.csv", index=False)
    return res, vd_cat, bi


if __name__ == "__main__":
    res, vd_cat, bi = main()
    print(json.dumps({k: v for k, v in res.items() if k != "hedonic"}, indent=1, default=float))
    print(pd.DataFrame(res["hedonic"]["coefficients"]).to_string()); print("R2", res["hedonic"]["r2"])
    print(vd_cat.head(20).to_string())
    print(bi[bi.celebrity == 1][["brand_name", "products", "price_level_vs_typical", "percentile"]].to_string())
    print(bi.head(10)[["brand_name", "products", "price_level_vs_typical"]].to_string())
    print(bi.tail(10)[["brand_name", "products", "price_level_vs_typical"]].to_string())
