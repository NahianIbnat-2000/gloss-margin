"""Can ingredient-matching choices move similarity up as well as down? (D54)

The earlier claim that matching errors "can only hide a match" was too strong. Errors and modelling choices act in both
directions on the Jaccard index J = |A n B| / |A u B|:
  - a false split (one ingredient, two names) lowers J;
  - a false merge (two ingredients, one name) raises J;
  - a real ingredient dropped from only one of two lists raises J (the union shrinks); dropped from both, it lowers J;
  - non-ingredient text kept on both lists (for example a shared shade or 'may contain' block) raises J;
  - two ingredients fused into one token lowers J.
This script measures how the close-pair results respond to alternative, defensible treatments. Each variant is a
sensitivity check, not a corrected estimate.

Variants
  base            engine 1.4, all list-0 ingredients (the published results)
  no_optional     'may contain' (+/-) ingredients removed: tests inflation from shared shade-pigment blocks
  no_colourants   all Colour Index (CI) ingredients removed: tests how much colour cosmetics overlap rests on pigments
  unmerged_1_4    engine 1.4 redirects undone (gloss-key, slash-synonym, typo-repair, broken-bracket, label-prefix,
                  qualifier-stripped, follows-redirect): each such string keeps its own identity
  raw_strings     no canonical mapping at all: identity = normalised original string (lowercase, spaces collapsed)
  common_only     only the top tenth of ingredients by use (where matching accuracy was 97.9%)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/similarity"))
import similarity as S  # noqa: E402
import dupe_economy as D  # noqa: E402

REDIRECTS = {"gloss-key", "slash-synonym", "typo-repair", "broken-bracket", "broken-bracket+gloss-key", "label-prefix",
             "qualifier-stripped", "follows-redirect"}


def long_table():
    con = duckdb.connect(str(S.DB), read_only=True)
    prods = con.execute("""SELECT product_id, brand_id, brand_name, product_name, harmonised_category, comparison_category,
                           n_ingredients, duplicate_observation, formula_family_id, formula_family_size
                           FROM products WHERE in_similarity_sample AND is_family_representative ORDER BY product_id""").df()
    pi = con.execute("""SELECT pi.product_id, pi.ingredient_id, pi.original_name, pi.optional, pi.disclosed_order AS r,
                               i.canonical_name, v.mapping_method
                        FROM product_ingredients pi JOIN products p USING(product_id)
                        JOIN ingredients i USING(ingredient_id)
                        LEFT JOIN ingredient_variants v ON v.original_name = pi.original_name
                        WHERE p.in_similarity_sample AND p.is_family_representative AND pi.list_index = 0""").df()
    con.close()
    return prods, pi


def variant(pi: pd.DataFrame, name: str) -> pd.DataFrame:
    d = pi.copy()
    if name == "no_optional":
        d = d[~d.optional]
    elif name == "no_colourants":
        d = d[~d.canonical_name.str.startswith("CI ")]
    elif name == "unmerged_1_4":
        m = d.mapping_method.isin(REDIRECTS)
        d.loc[m, "ingredient_id"] = "RAW:" + d.loc[m, "original_name"].str.lower()
    elif name == "raw_strings":
        d["ingredient_id"] = "RAW:" + d.original_name.str.lower().str.replace(r"\s+", " ", regex=True).str.strip()
    elif name == "common_only":
        use = d.groupby("ingredient_id").product_id.nunique()
        keep = use[use >= np.quantile(use, 0.9)].index
        d = d[d.ingredient_id.isin(keep)]
    return d.groupby(["product_id", "ingredient_id"], as_index=False).r.min()


def main():
    prods, pi = long_table()
    pr = D.prices()
    out, base_close = {}, None
    for name in ["base", "no_optional", "no_colourants", "unmerged_1_4", "raw_strings", "common_only"]:
        M = S.from_long(prods, variant(pi, name))
        d = D.add_prices(D.all_pairs(M), pr)
        close = set(map(tuple, d.loc[d.jaccard >= .7, ["a", "b"]].values))
        if name == "base":
            base_close = close
        s = D.summarise(d)
        out[name] = {"ingredients": int(M.X.shape[1]),
                     **{k: s[k] for k in ("jaccard>=0.5", "jaccard>=0.7", "jaccard>=0.9")},
                     "close_pairs_also_in_base": len(close & base_close), "base_close_pairs_lost": len(base_close - close),
                     "new_close_pairs": len(close - base_close)}
    # how much of the shared set of base close pairs is pigment / optional
    M = S.from_long(prods, variant(pi, "base"))
    d = D.add_prices(D.all_pairs(M), pr)
    close = d[d.jaccard >= .7]
    ids = M.ingredients
    names = pi.drop_duplicates("ingredient_id").set_index("ingredient_id").canonical_name
    opt = pi.groupby(["product_id", "ingredient_id"]).optional.any()
    pos = pd.Series(range(len(M.products)), index=M.products.product_id)
    shares_ci, shares_opt = [], []
    for r in close.itertuples():
        a, b = M.X[pos[r.a]].indices, M.X[pos[r.b]].indices
        sh = ids[np.intersect1d(a, b)]
        shares_ci.append(np.mean([str(names.get(x, "")).startswith("CI ") for x in sh]))
        shares_opt.append(np.mean([bool(opt.get((r.a, x), False)) or bool(opt.get((r.b, x), False)) for x in sh]))
    out["close_pair_shared_sets"] = {"median_share_colourants": round(float(np.median(shares_ci)), 3),
                                     "median_share_optional": round(float(np.median(shares_opt)), 3),
                                     "pairs_where_half_or_more_shared_are_colourants": int(np.sum(np.array(shares_ci) >= .5))}
    # validation sample bound on false merges (rule of three style, exact binomial upper bound)
    from scipy.stats import beta
    out["false_merge_upper_95_strings"] = round(float(beta.ppf(0.95, 1, 300)), 4)
    p = ROOT / "outputs/tables/error_direction.json"
    p.write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
