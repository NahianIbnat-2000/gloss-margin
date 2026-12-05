"""02 Dupe Economy: how alike are cross-brand products, and how far apart are their prices? EXPLORATORY (D49).

P5 was not passed (engine 1.4: 86.7% vs 95%). Every output carries that status. Descriptive only: no causal claims.

Design (fixed before results were viewed):
- Universe: similarity sample with same-brand formula families collapsed (D31). Pairs: two products of different brands
  in the same harmonised category. Similarity: Jaccard on canonical ingredient sets (simplest to explain; the blind
  relevance check that would choose a method is not done, so TF-IDF agreement is reported alongside).
- Close match: Jaccard >= 0.7. Near-identical list: Jaccard >= 0.9. Thresholds 0.5 / 0.7 / 0.9 all reported.
- Price gap: higher / lower unit price per 100 mL or g, both products in the unit-price sample with the same unit.
- Two denominators (D54): all cross-brand same-category pairs (counts of overlap), and the subset of those pairs where
  both products have a unit price in the same unit (all price statistics). They must not be mixed in one sentence.
- Baseline: all cross-brand same-category pairs.
- Robustness: Jaccard on common ingredients only (top-decile occurrence, where P5 accuracy was 97.9%), and on the
  similarity sample without collapsing families.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/similarity"))
import similarity as S  # noqa: E402

OUT = ROOT / "outputs/tables"
STATUS = "EXPLORATORY: ingredient matching did not pass its pre-set check (86.7% vs 95% target; 0 false merges)"
THRESHOLDS = (0.5, 0.7, 0.9)


def prices() -> pd.DataFrame:
    con = duckdb.connect(str(S.DB), read_only=True)
    p = con.execute("""SELECT p.product_id, pp.listed_price, pp.unit_price_per_100, pp.unit_price_unit, p.in_unit_price_sample
                       FROM products p JOIN product_prices pp USING(product_id)""").df()
    con.close()
    return p.drop_duplicates("product_id").set_index("product_id")


def all_pairs(M: S.IngredientMatrix, X=None) -> pd.DataFrame:
    """Every cross-brand pair within a harmonised category with its Jaccard (i < j)."""
    X = M.X if X is None else X
    P = M.products
    out = []
    for cat, idx in P.groupby("harmonised_category").indices.items():
        if len(idx) < 2:
            continue
        sub = X[idx]
        J = S.jaccard_block(sub, np.arange(len(idx)))
        iu, ju = np.triu_indices(len(idx), 1)
        b = P.brand_id.to_numpy()[idx]
        keep = b[iu] != b[ju]
        out.append(pd.DataFrame({"a": P.product_id.to_numpy()[idx][iu[keep]], "b": P.product_id.to_numpy()[idx][ju[keep]],
                                 "category": cat, "jaccard": J[iu[keep], ju[keep]]}))
    return pd.concat(out, ignore_index=True)


def add_prices(pairs: pd.DataFrame, pr: pd.DataFrame) -> pd.DataFrame:
    ok = pr[pr.in_unit_price_sample & pr.unit_price_per_100.gt(0)]
    d = pairs[pairs.a.isin(ok.index) & pairs.b.isin(ok.index)].copy()
    ua, ub = ok.loc[d.a, "unit_price_unit"].to_numpy(), ok.loc[d.b, "unit_price_unit"].to_numpy()
    d = d[ua == ub].copy()
    pa, pb = ok.loc[d.a, "unit_price_per_100"].to_numpy(), ok.loc[d.b, "unit_price_per_100"].to_numpy()
    d["price_a"], d["price_b"] = pa, pb
    d["ratio"] = np.maximum(pa, pb) / np.minimum(pa, pb)
    return d


def summarise(d: pd.DataFrame) -> dict:
    out = {}
    for t in THRESHOLDS:
        x = d[d.jaccard >= t]
        out[f"jaccard>={t}"] = {"pairs": int(len(x)), "median_ratio": round(float(x.ratio.median()), 2) if len(x) else None,
                                "share_ratio_ge_2": round(float((x.ratio >= 2).mean()), 3) if len(x) else None,
                                "share_ratio_ge_3": round(float((x.ratio >= 3).mean()), 3) if len(x) else None,
                                "categories": int(x.category.nunique())}
    out["all_cross_brand_pairs"] = {"pairs": int(len(d)), "median_ratio": round(float(d.ratio.median()), 2),
                                    "share_ratio_ge_2": round(float((d.ratio >= 2).mean()), 3),
                                    "share_ratio_ge_3": round(float((d.ratio >= 3).mean()), 3)}
    return out


def bins(d: pd.DataFrame) -> pd.DataFrame:
    edges = [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0001]
    d = d.assign(bin=pd.cut(d.jaccard, edges, right=False))
    g = d.groupby("bin", observed=True).ratio
    return pd.DataFrame({"pairs": g.size(), "median_ratio": g.median().round(2),
                         "p25": g.quantile(.25).round(2), "p75": g.quantile(.75).round(2),
                         "share_ge_2": g.apply(lambda r: (r >= 2).mean()).round(3)}).reset_index().assign(bin=lambda x: x.bin.astype(str))


def main():
    M = S.load_matrix(collapse_families=True)
    pr = prices()
    pairs = all_pairs(M)
    d = add_prices(pairs, pr)
    res = {"status": STATUS, "products": int(M.X.shape[0]), "categories": int(M.products.harmonised_category.nunique()),
           "cross_brand_pairs_all": int(len(pairs)), "cross_brand_pairs_with_comparable_unit_price": int(len(d)),
           "all_pairs_counts": {f"jaccard>={t}": int((pairs.jaccard >= t).sum()) for t in THRESHOLDS},
           "main": summarise(d), "spearman_jaccard_vs_log_ratio": round(float(d.jaccard.corr(np.log(d.ratio), method="spearman")), 3)}
    # robustness 1: common ingredients only
    common = M.df >= np.quantile(M.df[M.df > 0], 0.9)
    Xc = M.X[:, np.where(common)[0]]
    dc = add_prices(all_pairs(M, Xc), pr)
    res["robust_common_ingredients_only"] = {"ingredients_kept": int(common.sum()), **summarise(dc),
                                             "overlap_of_close_pairs_with_main": round(float(len(
                                                 set(map(tuple, d[d.jaccard >= .7][["a", "b"]].values)) & set(map(tuple, dc[dc.jaccard >= .7][["a", "b"]].values)))
                                                 / max(1, (d.jaccard >= .7).sum())), 3)}
    # robustness 2: families not collapsed
    Mf = S.load_matrix(collapse_families=False)
    res["robust_families_not_collapsed"] = summarise(add_prices(all_pairs(Mf), pr))
    # method agreement: share of close Jaccard pairs that are also TF-IDF cosine >= 0.7
    A = S.tfidf(M)
    pos = pd.Series(range(M.X.shape[0]), index=M.products.product_id)
    close = d[d.jaccard >= .7]
    cos = np.asarray(A[pos[close.a].values].multiply(A[pos[close.b].values]).sum(axis=1)).ravel()
    res["tfidf_cosine_on_close_pairs"] = {"median": round(float(np.median(cos)), 3), "share_ge_0.7": round(float((cos >= .7).mean()), 3)}
    # disclosed order: do shared ingredients appear in the same order? (Kendall tau on shared ingredients)
    from scipy.stats import kendalltau
    taus = []
    for r in d[d.jaccard >= .9].itertuples():
        ra, rb = M.rank[pos[r.a]], M.rank[pos[r.b]]
        shared = np.intersect1d(ra.indices, rb.indices)
        if len(shared) >= 3:
            taus.append(kendalltau(ra[:, shared].toarray().ravel(), rb[:, shared].toarray().ravel()).statistic)
    taus = np.array(taus)
    res["order_of_near_identical_lists"] = {"pairs": int(len(taus)), "identical_order": int((taus > 0.999).sum()),
                                            "median_kendall_tau": round(float(np.median(taus)), 3)}
    res["list_length"] = {"median_close_pairs": float(M.products.set_index("product_id").loc[pd.unique(close[["a", "b"]].values.ravel()), "n_ingredients"].median()),
                          "median_all": float(M.products.n_ingredients.median())}
    # outputs
    OUT.mkdir(parents=True, exist_ok=True)
    b = bins(d); b.to_csv(OUT / "dupe_similarity_bins.csv", index=False)
    res["bins"] = b.to_dict("records")
    meta = M.products.set_index("product_id")[["brand_name", "product_name", "harmonised_category"]]
    ex = close.sort_values(["jaccard", "ratio"], ascending=[False, False])
    ex = ex.join(meta.add_suffix("_a"), on="a").join(meta.add_suffix("_b"), on="b")
    ex["unit"] = pr.loc[ex.a, "unit_price_unit"].to_numpy()
    ex.to_csv(OUT / "dupe_close_pairs.csv", index=False)
    cat = close.groupby("category").agg(pairs=("ratio", "size"), median_ratio=("ratio", "median")).round(2)
    cat = cat.join(d.groupby("category").size().rename("all_pairs")).sort_values("pairs", ascending=False)
    cat.to_csv(OUT / "dupe_by_category.csv")
    res["by_category"] = cat.reset_index().to_dict("records")
    json.dump(res, open(OUT / "dupe_economy.json", "w"), indent=1, default=str)
    return res


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: v for k, v in r.items() if k not in ("bins", "by_category")}, indent=1))
