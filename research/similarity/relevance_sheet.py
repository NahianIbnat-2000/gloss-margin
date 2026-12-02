"""Blind product-pair relevance sheet for retrieval validation.

Relevance is judged from observable product facts (type, format, intended use, size) - never from ingredients,
prices or similarity scores, which are hidden from the reviewer. Strata mix random same-category pairs, candidate
pairs proposed by the methods under test, and cross-category controls, so labels do not depend on any one score.
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261203
OUT = ROOT / "outputs/audit"


def main():
    rng = np.random.default_rng(SEED)
    con = duckdb.connect(str(ROOT / "data/processed/gloss_margin.duckdb"), read_only=True)
    P = con.execute("SELECT product_id, brand_id FROM products WHERE in_similarity_sample").df()
    raw = pd.read_csv(ROOT / "data/raw/product_info.csv")
    meta = con.execute("SELECT product_id, brand_name, product_name, primary_category, secondary_category, tertiary_category, harmonised_category, size, product_format FROM products").df()
    con.close()
    meta = meta.merge(raw[["product_id", "highlights"]], on="product_id", how="left").set_index("product_id")
    P = P.merge(meta[["harmonised_category"]], left_on="product_id", right_index=True)
    big = P.harmonised_category.value_counts()
    big = big[big >= 50].index
    pairs = []
    # S1: random same-category, different-brand pairs
    while sum(1 for p in pairs if p[2] == "S1") < 120:
        c = rng.choice(big); g = P[P.harmonised_category == c]
        a, b = g.sample(2, random_state=int(rng.integers(1e9))).itertuples(index=False)
        if a.brand_id != b.brand_id:
            pairs.append((a.product_id, b.product_id, "S1", None, None))
    # S2: candidates from the methods under test (cross-brand top-5 of any method), equal draw per method
    for meth in ("jaccard", "tfidf", "position"):
        nn = pd.read_parquet(ROOT / f"outputs/internal/nn_top10_{meth}_EXPLORATORY.parquet")
        nn = nn[(nn["rank"] <= 5) & ~nn.same_brand]
        s = nn.sample(50, random_state=int(rng.integers(1e9)))
        pairs += [(r.product_id, r.neighbour_id, "S2", meth, r["rank"]) for _, r in s.iterrows()]
    # S3: cross-category controls
    while sum(1 for p in pairs if p[2] == "S3") < 30:
        a, b = P.sample(2, random_state=int(rng.integers(1e9))).itertuples(index=False)
        if a.harmonised_category != b.harmonised_category:
            pairs.append((a.product_id, b.product_id, "S3", None, None))
    key = pd.DataFrame(pairs, columns=["product_a", "product_b", "stratum", "proposed_by_method", "method_rank"])
    key["a_sorted"] = key[["product_a", "product_b"]].min(axis=1); key["b_sorted"] = key[["product_a", "product_b"]].max(axis=1)
    key = key.drop_duplicates(["a_sorted", "b_sorted"]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    key.insert(0, "pair_id", [f"RP-{i + 1:03d}" for i in range(len(key))])
    key.drop(columns=["a_sorted", "b_sorted"]).assign(seed=SEED).to_csv(OUT / "relevance_pairs_KEY_do_not_open_before_review.csv", index=False)
    cols = ["brand_name", "product_name", "primary_category", "secondary_category", "tertiary_category", "size", "product_format", "highlights"]
    A = meta.loc[key.product_a, cols].reset_index(drop=True).add_prefix("A_")
    B = meta.loc[key.product_b, cols].reset_index(drop=True).add_prefix("B_")
    sheet = pd.concat([key[["pair_id"]], A, B], axis=1).assign(
        relevance="", reviewer_comment="")
    sheet.to_csv(OUT / "relevance_review_sheet_BLIND.csv", index=False)
    (OUT / "relevance_review_instructions.txt").write_text(
        """Product-pair relevance review (blind)
For each pair, judge whether a shopper could reasonably compare the two products as alternatives, using ONLY what you can observe:
product type, format (cream, oil, stick, spray...), intended use and area, and size class. Do not judge formulation or efficacy.
relevance: 2 = comparable (same type, format and use) | 1 = partly comparable (same use, different format or a clearly different sub-type) | 0 = not comparable
Ingredients, prices and similarity scores are deliberately hidden. Do not open the KEY file until all rows are labelled.
""")
    print(key.stratum.value_counts(), len(sheet))


if __name__ == "__main__":
    main()
