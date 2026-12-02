"""Phase 2: build the Gloss Margin research database (DuckDB + Parquet) from raw sources.

Raw files are read, never modified. Every derived row carries a source_id.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/ingredients"))
import engine as E  # noqa: E402

RAW = ROOT / "data/raw/product_info.csv"
PROC = ROOT / "data/processed"; PROC.mkdir(parents=True, exist_ok=True)
META = ROOT / "data/metadata"; META.mkdir(parents=True, exist_ok=True)
AUD = ROOT / "outputs/audit"; AUD.mkdir(parents=True, exist_ok=True)
DB = PROC / "gloss_margin.duckdb"
DATASET_VERSION = "2026.12.02-e"
SNAPSHOT = "2023-03"  # month stated in the dataset description (secondary sources); exact day unknown

EXCLUDE_CATS = {"Value & Gift Sets", "Mini Size", "Tools", "Brushes & Applicators", "Accessories",
                "Candles & Home Scents", "High Tech Tools", "Beauty Tools", "Hair Tools", "Beauty Accessories"}
SIZE_RE = re.compile(r"(\d*\.?\d+)\s*(fl\.?\s*oz|oz|ml|g|kg|l)\b", re.I)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_size(s):
    if not isinstance(s, str):
        return None, None, "missing"
    metric = [(float(v), u.lower()) for v, u in SIZE_RE.findall(s) if u.lower() in ("ml", "g", "kg", "l")]
    if not metric:
        return None, None, "no_metric_unit"
    vals = {(v, u) for v, u in metric}
    if len(vals) > 1:
        return None, None, "multiple_quantities"
    v, u = metric[0]
    return ({"kg": v * 1000, "l": v * 1000}.get(u, v), "g" if u in ("g", "kg") else "ml", "parsed")


def run():
    d = pd.read_csv(RAW)
    raw_hash = sha(RAW)

    # ---------------- ingredients
    parsed = d.ingredients.map(E.parse_raw)
    d["ing_status"] = parsed.map(lambda x: x[0])
    all_tokens = [t for st, lists in parsed for l in lists for t in l.tokens]
    mapping, _ = E.build_mapping(all_tokens)
    canon_names = sorted({c for t in set(all_tokens) for c, _, _ in E.canonical_list(t, mapping)})
    ing_id = {c: f"I{i:05d}" for i, c in enumerate(canon_names, 1)}
    ingredients = pd.DataFrame({"ingredient_id": [ing_id[c] for c in canon_names], "canonical_name": canon_names,
                                "reference_identifier": [c if c.startswith("CI ") else None for c in canon_names],
                                "common_name": [E.CI_COMMON_NAME.get(c) for c in canon_names],
                                "verified_function_where_available": None})
    variants = []
    for t in sorted(set(all_tokens)):
        cl = E.canonical_list(t, mapping)
        if not cl:
            variants.append(dict(original_name=t, ingredient_id=None, mapping_method=mapping[t][1], mapping_confidence="none",
                                 reference_source=None, manual_verification_status="unreviewed"))
        for c, meth, conf in cl:
            variants.append(dict(original_name=t, ingredient_id=ing_id[c], mapping_method=meth, mapping_confidence=conf,
                                 reference_source="colour index number in raw text" if meth.startswith("colour") else "rule-based normalisation",
                                 manual_verification_status="unreviewed"))
    variants = pd.DataFrame(variants)
    pi_rows = []
    for pid, (st, lists) in zip(d.product_id, parsed):
        for li, l in enumerate(lists):
            order = 0
            for t, opt in zip(l.tokens, l.optional):
                for c, meth, conf in E.canonical_list(t, mapping):
                    order += 1
                    pi_rows.append(dict(product_id=pid, list_index=li, list_header=l.header, ingredient_id=ing_id[c],
                                        original_name=t, disclosed_order=order, optional=opt,
                                        parsing_confidence=conf, source_id="SRC_SEPHORA"))
    product_ingredients = pd.DataFrame(pi_rows)

    # ---------------- products and analytical flags
    sz = d["size"].map(parse_size)
    d["size_qty"] = sz.map(lambda x: x[0]); d["size_unit"] = sz.map(lambda x: x[1]); d["size_status"] = sz.map(lambda x: x[2])
    d["category_path"] = d.primary_category + " > " + d.secondary_category.fillna("") + " > " + d.tertiary_category.fillna("")
    d["comparison_category"] = d.tertiary_category.fillna(d.secondary_category)
    n_single = product_ingredients[product_ingredients.list_index == 0].groupby("product_id").size()
    d["n_ingredients"] = d.product_id.map(n_single).fillna(0).astype(int)
    d["is_fragrance"] = d.primary_category.eq("Fragrance")
    d["comparable_category"] = (~d.secondary_category.isin(EXCLUDE_CATS) & ~d.comparison_category.isin(EXCLUDE_CATS)
                                & ~d.primary_category.isin(["Mini Size", "Gifts", "Tools & Brushes"]))
    d["set_or_mini"] = (d.secondary_category.isin(["Value & Gift Sets", "Mini Size"]) | d.primary_category.eq("Mini Size")
                        | d.product_name.str.contains(r"\b(?:mini|set|kit|duo|trio)\b", case=False, regex=True))
    key = d.brand_name.str.lower() + "|" + d.product_name.str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.strip()
    d["same_name_group"] = key.duplicated(keep=False)
    # duplicate observation = same brand, name, parsed size and listed price; the first record (lowest row) is kept.
    dkey = key + "|" + d.size_qty.astype(str) + d.size_unit.astype(str) + "|" + d.price_usd.astype(str)
    d["duplicate_observation"] = dkey.duplicated(keep="first") & d.size_status.eq("parsed")
    # same name but different size or price = legitimate variant, kept
    d["size_or_price_variant"] = d.same_name_group & ~dkey.duplicated(keep=False)
    d["same_name_duplicate"] = d.duplicate_observation  # backward-compatible name
    # ---- harmonised analytical category (original fields preserved)
    d["harmonised_category"] = d.comparison_category
    d["harmonisation_rule"] = None
    lipM = d.primary_category.eq("Makeup") & d.tertiary_category.eq("Lip Balm & Treatment")
    lipS = d.primary_category.eq("Skincare") & d.secondary_category.eq("Lip Balms & Treatments")
    lip = lipM | lipS
    scrub = d.product_name.str.contains(r"scrub|exfoliat|polish", case=False, na=False)
    kit = d.product_name.str.contains(r"\b(?:duo|set|kit|trio|bundle)\b| with mini ", case=False, na=False)
    d["lip_tinted"] = lip & d.product_name.str.contains(r"tint|colou?r|lipstick|gloss|blush|shade|stain", case=False, na=False)
    d.loc[lip & ~scrub & ~kit, "harmonised_category"] = "Lip Balms & Treatments"
    d.loc[lip & ~scrub & ~kit, "harmonisation_rule"] = "D19b: Makeup 'Lip Balm & Treatment' + Skincare 'Lip Balms & Treatments'"
    d.loc[lip & scrub, "harmonised_category"] = "Lip Scrubs & Exfoliants"
    d.loc[lip & scrub, "harmonisation_rule"] = "D19b exception: scrub/exfoliant kept separate"
    d.loc[lip & kit & ~scrub, "harmonised_category"] = "Lip Sets (excluded from harmonised lip category)"
    d.loc[lip & kit & ~scrub, "harmonisation_rule"] = "D19b exception: multi-product kit"
    d["usable_single_list"] = d.ing_status.eq("single") & d.n_ingredients.ge(5)
    d["in_similarity_sample"] = d.usable_single_list & d.comparable_category & ~d.is_fragrance & ~d.duplicate_observation  # D23
    # D31 formula families: same brand + identical canonical ingredient set (list 0) = one formula (shades, sizes)
    sets = (product_ingredients[product_ingredients.list_index == 0].groupby("product_id").ingredient_id
            .apply(lambda x: hashlib.sha1("|".join(sorted(set(x))).encode()).hexdigest()[:12]))
    fam_key = d.brand_id.astype(str) + "-" + d.product_id.map(sets).fillna("none")
    d["formula_family_id"] = np.where(d.usable_single_list, "FF-" + fam_key, None)
    fam_in = d[d.in_similarity_sample].sort_values("product_id").groupby("formula_family_id").product_id
    d["formula_family_size"] = d.formula_family_id.map(fam_in.size()).astype("Int64")
    reps = set(fam_in.first())
    d["is_family_representative"] = d.product_id.isin(reps)
    d["in_unit_price_sample"] = d.in_similarity_sample & d.size_status.eq("parsed") & ~d.set_or_mini & ~d.duplicate_observation
    mini_only = d.product_name.str.contains(r"\bmini\b", case=False, na=False) | d.primary_category.eq("Mini Size") | d.secondary_category.eq("Mini Size")
    setkit = d.secondary_category.eq("Value & Gift Sets") | d.product_name.str.contains(r"\b(?:set|kit|duo|trio)\b", case=False, na=False)
    # sensitivity: add minis that have one reliable metric size (sets/kits still excluded); category from the full-size tree
    d["in_unit_price_sensitivity_with_minis"] = (d.usable_single_list & ~d.is_fragrance & d.size_status.eq("parsed") & ~setkit
                                                 & ~d.duplicate_observation & (d.comparable_category | mini_only))
    d["in_hedonic_sample"] = d.comparable_category & ~d.is_fragrance
    products = d.rename(columns={"product_id": "source_product_id"}).assign(
        product_id=lambda x: x.source_product_id, observation_date=SNAPSHOT, source_id="SRC_SEPHORA",
        product_format=d.variation_type)[[
            "product_id", "source_product_id", "brand_id", "brand_name", "product_name", "primary_category",
            "secondary_category", "tertiary_category", "comparison_category", "category_path", "size", "size_qty",
            "size_unit", "size_status", "product_format", "observation_date", "source_id", "ing_status", "n_ingredients",
            "is_fragrance", "comparable_category", "set_or_mini", "same_name_duplicate", "usable_single_list",
            "in_similarity_sample", "in_unit_price_sample", "in_unit_price_sensitivity_with_minis", "in_hedonic_sample",
            "harmonised_category", "harmonisation_rule", "formula_family_id", "formula_family_size", "is_family_representative", "lip_tinted", "duplicate_observation", "size_or_price_variant", "same_name_group", "limited_edition", "new", "online_only",
            "out_of_stock", "sephora_exclusive", "child_count", "rating", "reviews", "loves_count"]]
    prices = pd.DataFrame({
        "product_id": d.product_id, "retailer": "Sephora", "country": "US", "currency": "USD",
        "listed_price": d.price_usd, "promotional_price": d.sale_price_usd, "value_price": d.value_price_usd,
        "observation_date": SNAPSHOT, "price_type": "listed (historical snapshot)", "source_id": "SRC_SEPHORA",
        "unit_price_per_100": (d.price_usd / d.size_qty * 100).where(d.size_status.eq("parsed")),
        "unit_price_unit": d.size_unit.where(d.size_status.eq("parsed")).map({"ml": "USD per 100 mL", "g": "USD per 100 g"}),
    })

    # ---------------- reference tables built in research/corporate_finance (see registry.py)
    ref = ROOT / "data/reference"
    brands = pd.read_csv(ref / "brands.csv") if (ref / "brands.csv").exists() else d[["brand_id", "brand_name"]].drop_duplicates()
    ownership = pd.read_csv(ref / "ownership_history.csv") if (ref / "ownership_history.csv").exists() else pd.DataFrame(
        columns=["brand_id", "corporate_entity", "relationship_type", "ownership_percentage_where_disclosed",
                 "effective_start_date", "effective_end_date", "source_id", "verification_status"])
    transactions = pd.read_csv(ref / "transactions.csv")
    ppa = pd.read_csv(ref / "purchase_price_allocations.csv", dtype={"valuation_method": str})
    sources = pd.read_csv(ref / "sources.csv", dtype=str)
    ppa_versions = pd.read_csv(ref / "ppa_version_history.csv")
    tx_summary = pd.read_csv(ref / "transactions_accounting_summary.csv")
    sources.loc[sources.source_id == "SRC_SEPHORA", "file_hash"] = raw_hash

    tables = dict(products=products, product_prices=prices, ingredients=ingredients, ingredient_variants=variants,
                  product_ingredients=product_ingredients, brands=brands, ownership_history=ownership,
                  transactions=transactions, purchase_price_allocations=ppa, sources=sources,
                  ppa_version_history=ppa_versions, transactions_accounting_summary=tx_summary)
    if DB.exists():  # always rebuild from scratch; avoids DuckDB storage-version clashes between machines
        DB.unlink()
    con = duckdb.connect(str(DB))
    for name, df in tables.items():
        df.to_parquet(PROC / f"{name}.parquet", index=False)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_parquet('{PROC / (name + '.parquet')}')")
    con.execute("CREATE OR REPLACE TABLE research_outputs (output_id VARCHAR, dataset_version VARCHAR, method_version VARCHAR, "
                "model_specification VARCHAR, generation_date DATE, validation_status VARCHAR)")
    con.execute("INSERT INTO research_outputs VALUES ('phase2_build', ?, 'engine-1.4-frozen', 'database build', CURRENT_DATE, 'integrity-checked')",
                [DATASET_VERSION])

    # ---------------- integrity checks
    checks = {
        "product_id unique": con.execute("SELECT COUNT(*) = COUNT(DISTINCT product_id) FROM products").fetchone()[0],
        "every price row has a product": con.execute("SELECT COUNT(*)=0 FROM product_prices p LEFT JOIN products q USING(product_id) WHERE q.product_id IS NULL").fetchone()[0],
        "every product_ingredient has an ingredient": con.execute("SELECT COUNT(*)=0 FROM product_ingredients a LEFT JOIN ingredients b USING(ingredient_id) WHERE b.ingredient_id IS NULL").fetchone()[0],
        "listed price positive": con.execute("SELECT MIN(listed_price) > 0 FROM product_prices").fetchone()[0],
        "promotional price <= listed": con.execute("SELECT COUNT(*)=0 FROM product_prices WHERE promotional_price > listed_price").fetchone()[0],
        "fragrance never in similarity sample": con.execute("SELECT COUNT(*)=0 FROM products WHERE is_fragrance AND in_similarity_sample").fetchone()[0],
        "one snapshot ownership row per brand": con.execute("SELECT COUNT(*)=0 FROM (SELECT brand_name FROM ownership_history WHERE valid_at_snapshot GROUP BY 1 HAVING COUNT(*)<>1)").fetchone()[0],
        "relationship_type in fixed vocabulary": con.execute("SELECT COUNT(*)=0 FROM ownership_history WHERE relationship_type NOT IN ('full ownership','controlling ownership','minority investment','joint venture','licensing arrangement','distribution relationship','independently owned business','unresolved ownership')").fetchone()[0],
        "no unresolved brand coded independent": con.execute("SELECT COUNT(*)=0 FROM ownership_history WHERE relationship_type='independently owned business' AND evidence_level='none'").fetchone()[0],
        "sizes positive where parsed": con.execute("SELECT COUNT(*)=0 FROM products WHERE size_status='parsed' AND size_qty<=0").fetchone()[0],
        "every brand in products is in brands": con.execute("SELECT COUNT(*)=0 FROM (SELECT DISTINCT brand_id FROM products) p LEFT JOIN brands b USING(brand_id) WHERE b.brand_id IS NULL").fetchone()[0],
        "PPA lines reconcile to transaction totals": True,
    }
    # PPA reconciliation: for each transaction with a 'total' row, sum of components equals total within 0.15m
    for tid, g in ppa.groupby("transaction_id"):
        comp = g[g.row_role == "component"].disclosed_amount_usd_m.sum()
        tot = g[g.row_role == "total_value"].disclosed_amount_usd_m
        if len(tot) and abs(comp - tot.iloc[0]) > 0.15:
            checks["PPA lines reconcile to transaction totals"] = False
            checks[f"PPA {tid} mismatch"] = f"{comp} vs {tot.iloc[0]}"

    # ---------------- sample construction report (fragrance exclusion counted explicitly)
    n = len(d)
    usable_comp = d.usable_single_list & d.comparable_category
    samp = {
        "raw_products": n,
        "fragrance_products_raw": int(d.is_fragrance.sum()), "fragrance_share_raw": round(d.is_fragrance.mean(), 4),
        "usable_single_list_comparable_incl_fragrance": int(usable_comp.sum()),
        "fragrance_removed_from_similarity": int((usable_comp & d.is_fragrance).sum()),
        "fragrance_removed_share_of_that_sample": round((usable_comp & d.is_fragrance).sum() / usable_comp.sum(), 4),
        "similarity_sample": int(d.in_similarity_sample.sum()),
        "unit_price_sample": int(d.in_unit_price_sample.sum()),
        "hedonic_sample_before_covariates": int(d.in_hedonic_sample.sum()),
        "multi_list_products_excluded_from_primary": int(d.ing_status.eq("multi").sum()),
        "multi_list_in_comparable_nonfragrance": int((d.ing_status.eq("multi") & d.comparable_category & ~d.is_fragrance).sum()),
        "duplicate_observations": int(d.duplicate_observation.sum()),
        "size_or_price_variants_kept": int(d.size_or_price_variant.sum()),
        "unit_price_sensitivity_with_minis": int(d.in_unit_price_sensitivity_with_minis.sum()),
        "formula_families_in_similarity_sample": int(d[d.in_similarity_sample].formula_family_id.nunique()),
        "products_in_multi_product_families": int((d.in_similarity_sample & (d.formula_family_size > 1)).sum()),
        "lip_harmonised": int(d.harmonised_category.eq("Lip Balms & Treatments").sum()),
        "lip_harmonised_from_makeup": int((d.harmonised_category.eq("Lip Balms & Treatments") & d.primary_category.eq("Makeup")).sum()),
        "lip_harmonised_from_skincare": int((d.harmonised_category.eq("Lip Balms & Treatments") & d.primary_category.eq("Skincare")).sum()),
        "lip_harmonised_tinted": int((d.harmonised_category.eq("Lip Balms & Treatments") & d.lip_tinted).sum()),
        "lip_scrubs_separate": int(d.harmonised_category.eq("Lip Scrubs & Exfoliants").sum()),
        "lip_kits_separate": int(d.harmonised_category.str.startswith("Lip Sets (").sum()),
        "similarity_categories_qualifying_harmonised": int(d[d.in_similarity_sample].groupby("harmonised_category")
                                                .agg(n=("product_id", "size"), b=("brand_id", "nunique"))
                                                .query("n >= 50 and b >= 10").shape[0]),
        "similarity_categories_qualifying": int(d[d.in_similarity_sample].groupby("comparison_category")
                                                .agg(n=("product_id", "size"), b=("brand_id", "nunique"))
                                                .query("n >= 50 and b >= 10").shape[0]),
        "distinct_raw_ingredient_strings": int(len(set(all_tokens))), "canonical_ingredients": len(canon_names),
        "unmapped_malformed_strings": int((variants.ingredient_id.isna()).sum()),
        "mapping_methods": variants.mapping_method.value_counts().to_dict(),
        "ingredient_rows": int(len(product_ingredients)),
        "integrity": {k: (bool(v) if isinstance(v, (bool, int)) else v) for k, v in checks.items()},
        "dataset_version": DATASET_VERSION, "raw_sha256": raw_hash,
    }
    (AUD / "sample_construction.json").write_text(json.dumps(samp, indent=2, default=str))
    con.close()
    return samp


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, default=str))
