"""P6 coverage metrics and assortment-concentration bounds under alternative assumptions for unresolved brands.

Assortment HHI uses shares of PRODUCT LISTINGS in Sephora's March 2023 US assortment. It is not a sales-based
market concentration measure and must never be reported as one.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/audit"


def load():
    d = pd.read_csv(ROOT / "data/raw/product_info.csv")
    o = pd.read_csv(ROOT / "data/reference/ownership_history.csv")
    s = o[o.valid_at_snapshot].drop_duplicates("brand_name")
    d = d.merge(s[["brand_name", "relationship_type", "operating_group", "evidence_level"]], on="brand_name", how="left")
    d["comparison_category"] = d.tertiary_category.fillna(d.secondary_category)
    return d, s


def coverage(d, s):
    n, nb = len(d), d.brand_name.nunique()
    rel_ok = d.relationship_type.ne("unresolved ownership")
    v1 = d.evidence_level.eq("V1")
    grp = d.operating_group.notna()
    m = {
        "products": n, "brands": nb,
        "P6_product_weighted_relationship_verified_V1": round((rel_ok & v1).mean(), 4),
        "product_weighted_relationship_verified_V1_or_V2": round(rel_ok.mean(), 4),
        "product_weighted_operating_group_known": round(grp.mean(), 4),
        "brand_weighted_relationship_verified_V1_or_V2": round(s.relationship_type.ne("unresolved ownership").mean(), 4),
        "brand_weighted_operating_group_known": round(s.operating_group.notna().mean(), 4),
        "product_weighted_controlling_or_full": round(d.relationship_type.isin(["controlling ownership", "full ownership"]).mean(), 4),
        "product_weighted_licensing": round(d.relationship_type.eq("licensing arrangement").mean(), 4),
        "product_weighted_minority_investment": round(d.relationship_type.eq("minority investment").mean(), 4),
        "product_weighted_joint_venture": round(d.relationship_type.eq("joint venture").mean(), 4),
        "unresolved_brands": int(s.relationship_type.eq("unresolved ownership").sum()),
        "products_in_unresolved_brands": int(d.relationship_type.eq("unresolved ownership").sum()),
        "rows_by_evidence_level": s.evidence_level.value_counts().to_dict(),
        "rows_by_relationship": s.relationship_type.value_counts().to_dict(),
        "P6_threshold": 0.90,
    }
    m["P6_passed"] = bool(m["P6_product_weighted_relationship_verified_V1"] >= 0.90)
    return m


def hhi(shares):
    return float((shares ** 2).sum() * 10000)


def bounds(d, min_products=50):
    rows = []
    for cat, g in d.groupby("comparison_category"):
        if len(g) < min_products:
            continue
        known = g[g.operating_group.notna()]
        unk = g[g.operating_group.isna()]
        firm_known = known.operating_group
        # lower bound: every unresolved brand is its own firm
        lo = pd.concat([firm_known, "U:" + unk.brand_name]).value_counts(normalize=True)
        # upper bound: all unresolved brands belong to the largest identified group in the category
        top = firm_known.value_counts().index[0] if len(firm_known) else "U:all"
        hi = pd.concat([firm_known, pd.Series([top] * len(unk), dtype=object)]).value_counts(normalize=True)
        rows.append(dict(comparison_category=cat, products=len(g), brands=g.brand_name.nunique(),
                         operating_group_coverage=round(len(known) / len(g), 3),
                         assortment_hhi_lower=round(hhi(lo)), assortment_hhi_upper=round(hhi(hi)),
                         brand_level_hhi=round(hhi(g.brand_name.value_counts(normalize=True))),
                         largest_identified_group=top))
    return pd.DataFrame(rows).sort_values("operating_group_coverage", ascending=False)


if __name__ == "__main__":
    d, s = load()
    m = coverage(d, s)
    cat = (d.assign(known=d.operating_group.notna(), rel=d.relationship_type.ne("unresolved ownership"))
           .groupby("comparison_category").agg(products=("product_id", "size"), operating_group_coverage=("known", "mean"),
                                               relationship_coverage=("rel", "mean")).round(3)
           .query("products >= 50").sort_values("operating_group_coverage", ascending=False))
    cat.to_csv(OUT / "ownership_coverage_by_category.csv")
    b = bounds(d)
    b.to_csv(OUT / "assortment_hhi_bounds_by_category.csv", index=False)
    un = (d[d.relationship_type.eq("unresolved ownership")].groupby("brand_name").size().sort_values(ascending=False)
          .rename("products"))
    un.to_csv(OUT / "unresolved_brands_by_products.csv")
    m["categories_50plus"] = len(cat)
    m["categories_with_operating_group_coverage_ge_0.9"] = int((cat.operating_group_coverage >= 0.9).sum())
    m["categories_with_operating_group_coverage_ge_0.75"] = int((cat.operating_group_coverage >= 0.75).sum())
    m["note"] = "Assortment shares of product listings, not sales. Not market concentration."
    (OUT / "ownership_coverage.json").write_text(json.dumps(m, indent=2))
    print(json.dumps(m, indent=2)); print(cat.head(12).to_string()); print(b.head(8).to_string()); print(un.head(30).to_string())
