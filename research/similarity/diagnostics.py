"""Phase 3 validation diagnostics (EXPLORATORY: P5 unresolved; internal only, not for publication).

Writes outputs/internal/phase3_diagnostics.json and supporting CSVs.
"""
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/similarity")); sys.path.insert(0, str(ROOT / "research/networks"))
import similarity as S  # noqa: E402
import graph as G  # noqa: E402

OUT = ROOT / "outputs/internal"; OUT.mkdir(parents=True, exist_ok=True)
K = 10
BANNER = "EXPLORATORY - ingredient mapping (P5) not yet validated. Not for publication."


def overlap(a: pd.DataFrame, b: pd.DataFrame, k=K) -> float:
    A = a[a["rank"] <= k].groupby("product_id").neighbour_id.apply(set)
    B = b[b["rank"] <= k].groupby("product_id").neighbour_id.apply(set)
    common = A.index.intersection(B.index)
    return float(np.mean([len(A[p] & B[p]) / k for p in common])) if len(common) else float("nan")


def subset_cols(M: S.IngredientMatrix, keep: np.ndarray) -> S.IngredientMatrix:
    return S.IngredientMatrix(M.X[:, keep], M.rank[:, keep], M.products, M.ingredients[keep])


def main():
    t0 = time.time()
    M = S.load_matrix()
    n, m = M.X.shape
    df = M.df
    con = duckdb.connect(str(S.DB), read_only=True)
    ing = con.execute("SELECT ingredient_id, canonical_name FROM ingredients").df().set_index("ingredient_id").canonical_name
    con.close()
    R = {"banner": BANNER, "matrix": {"products": n, "ingredients": m, "nonzeros": int(M.X.nnz),
                                      "density": round(M.X.nnz / (n * m), 5),
                                      "ingredients_in_one_product": int((df == 1).sum()),
                                      "share_ingredients_in_one_product": round(float((df == 1).mean()), 3),
                                      "top10_ubiquitous": {ing[c]: int(v) for c, v in sorted(zip(M.ingredients, df), key=lambda x: -x[1])[:10]}}}

    base = {meth: S.topk(M, meth, K) for meth in ("jaccard", "tfidf", "position")}
    R["method_agreement_overlap@10"] = {f"{a}~{b}": round(overlap(base[a], base[b]), 3)
                                        for a, b in [("jaccard", "tfidf"), ("jaccard", "position"), ("tfidf", "position")]}

    # rare and ubiquitous ingredient sensitivity
    sens = {}
    for name, keep in {"drop_df<=1": df > 1, "drop_df<=5": df > 5,
                       "drop_top1pct_df": df < np.quantile(df, 0.99), "drop_top20_df": df < np.sort(df)[-20]}.items():
        Mk = subset_cols(M, np.where(keep)[0])
        sens[name] = {meth: round(overlap(base[meth], S.topk(Mk, meth, K)), 3) for meth in ("jaccard", "tfidf")}
    R["sensitivity_overlap@10_vs_baseline"] = sens

    # uncertain mappings: remove only the matrix entries that came from medium-confidence rules
    con = duckdb.connect(str(S.DB), read_only=True)
    hi_pi = con.execute("""SELECT pi.product_id, pi.ingredient_id, MIN(pi.disclosed_order) AS r
                           FROM product_ingredients pi JOIN products p USING(product_id)
                           WHERE p.in_similarity_sample AND list_index=0 AND parsing_confidence='high' GROUP BY 1,2""").df()
    con.close()
    Mh = S.from_long(M.products, hi_pi)
    R["parse_uncertainty_overlap@10_high_confidence_entries_only"] = {meth: round(overlap(base[meth], S.topk(Mh, meth, K)), 3)
                                                                      for meth in ("jaccard", "tfidf")}
    R["share_of_matrix_entries_from_medium_confidence_rules"] = round(1 - Mh.X.nnz / M.X.nnz, 4)

    # simulated parse noise: drop 10% of each product's entries at random, 3 repetitions
    rng = np.random.default_rng(7)
    noise = []
    for rep in range(3):
        X = M.X.tocoo()
        keep = rng.random(len(X.data)) > 0.10
        Xn = sp.csr_matrix((X.data[keep], (X.row[keep], X.col[keep])), shape=M.X.shape)
        Rn = sp.csr_matrix((M.rank.tocoo().data[keep], (X.row[keep], X.col[keep])), shape=M.X.shape)
        Mn = S.IngredientMatrix(Xn, Rn, M.products, M.ingredients)
        noise.append({meth: overlap(base[meth], S.topk(Mn, meth, K)) for meth in ("jaccard", "tfidf")})
    R["stability_overlap@10_under_10pct_entry_dropout"] = {k_: round(float(np.mean([x[k_] for x in noise])), 3) for k_ in noise[0]}

    # list length
    mean_sim = {meth: base[meth].groupby("product_id").similarity.mean() for meth in base}
    L = M.products.set_index("product_id").n_ingredients
    R["list_length_spearman_with_mean_top10_similarity"] = {meth: round(float(spearmanr(L[s.index], s.values).statistic), 3)
                                                             for meth, s in mean_sim.items()}
    R["list_length_quartiles"] = L.quantile([0.25, 0.5, 0.75]).to_dict()

    # category definitions
    glob = S.topk(M, "jaccard", K, within=None)
    orig = S.topk(M, "jaccard", K, within="comparison_category")
    cat = M.products.set_index("product_id").harmonised_category
    R["category_sensitivity"] = {
        "overlap@10_harmonised_vs_original_category": round(overlap(base["jaccard"], orig), 3),
        "overlap@10_harmonised_vs_no_category_restriction": round(overlap(base["jaccard"], glob), 3),
        "share_of_unrestricted_top10_in_other_category": round(float((cat[glob.product_id].values != cat[glob.neighbour_id].values).mean()), 3)}

    # same-brand vs cross-brand
    R["same_brand_share_in_top10"] = {meth: round(float(t.same_brand.mean()), 3) for meth, t in base.items()}
    xb = S.topk(M, "jaccard", K, exclude_same_brand=True)
    R["cross_brand_only_top10_mean_jaccard"] = round(float(xb.similarity.mean()), 3)
    R["all_top10_mean_jaccard"] = round(float(base["jaccard"].similarity.mean()), 3)

    # identical lists (possible duplicates or shade/size variants)
    j1 = base["jaccard"][base["jaccard"].similarity >= 0.999]
    R["identical_ingredient_list_pairs_top10"] = {"directed_pairs": int(len(j1)), "same_brand_share": round(float(j1.same_brand.mean()), 3) if len(j1) else None}

    # graph threshold and community stability (Jaccard, k=10)
    prof = G.threshold_profile(base["jaccard"], K, [0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    prof.to_csv(OUT / "graph_threshold_profile.csv", index=False)
    R["graph_threshold_profile"] = prof.round(3).to_dict(orient="records")
    g = G.knn_graph(base["jaccard"], K, min_sim=0.1)
    R["community_stability_leiden_full_graph"] = {str(res): G.community_stability(g, seeds=range(10), resolution=res) for res in (0.5, 1.0, 2.0)}
    R["full_graph_note"] = "kNN is built within categories, so the full graph splits into category components; full-graph ARI mostly reflects that split. See within-category results."
    within = {}
    for c in ["Moisturizers", "Face Serums", "Shampoo", "Foundation"]:
        ids = set(M.products.loc[M.products.harmonised_category == c, "product_id"].astype(str))
        sub = base["jaccard"][base["jaccard"].product_id.astype(str).isin(ids)]
        gc = G.knn_graph(sub, K, min_sim=0.1)
        within[c] = {"nodes": gc.vcount(), "components": len(gc.connected_components()),
                     **{f"res_{r}": G.community_stability(gc, seeds=range(10), resolution=r) for r in (0.5, 1.0)}}
    R["community_stability_within_category"] = within
    for meth, t in base.items():
        t.to_parquet(OUT / f"nn_top{K}_{meth}_EXPLORATORY.parquet", index=False)
    R["runtime_seconds"] = round(time.time() - t0, 1)
    (OUT / "phase3_diagnostics.json").write_text(json.dumps(R, indent=2, default=float))
    print(json.dumps(R, indent=2, default=float))


if __name__ == "__main__":
    main()
