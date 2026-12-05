"""Product-pair relevance evaluation of similarity measures (D55). EXPLORATORY.

Question: which measure best retrieves products a careful reader would judge OBSERVABLY COMPARABLE (same kind of
product, used the same way, with a similar disclosed ingredient profile)? This is not formulation, safety or clinical
equivalence, and it is not a test of advertised online "dupes".

Design (fixed before any label was made):
  queries   30 products from the collapsed similarity sample, seed 20261205, categories with 40+ products,
            at most 2 per category
  methods   jaccard, tfidf_cosine, weighted_jaccard (IDF-weighted), rank_cosine (position-weighted, IDF),
            composite (0.7 TF-IDF cosine + 0.15 same tertiary category + 0.15 size closeness; no price input)
  pool      union of each method's top 5 cross-brand, same-category candidates (TREC-style pooling)
  labels    graded 0/1/2 on the pooled pairs, shown without method names or scores, in random order:
              2 = same product type and use, and most main ingredients in common
              1 = same product type and use, partly similar ingredient profile
              0 = different type or use, or little in common
            Label sources are kept separate and named: AI review (Claude) now; a blind human sheet for Nahian.
  metrics   P@5 (relevant = grade >= 1 and, strict, grade 2), nDCG@5, pooled recall@5, ranking stability under
            10% ingredient drop-out, latency per query, P@5 by query list length, and with ubiquitous ingredients
            (used by 30%+ of products in a category) removed.
Usage:  python research/similarity/relevance_eval.py pool      -> writes the two sheets
        python research/similarity/relevance_eval.py score     -> needs a filled label file
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/similarity"))
import similarity as S  # noqa: E402

AUD, OUT = ROOT / "outputs/audit", ROOT / "outputs/tables"
SEED, NQ, K = 20261205, 30, 5
METHODS = ["jaccard", "tfidf_cosine", "weighted_jaccard", "rank_cosine", "composite"]


def load():
    import duckdb
    M = S.load_matrix(collapse_families=True)
    con = duckdb.connect(str(S.DB), read_only=True)
    meta = con.execute("""SELECT p.product_id, p.tertiary_category, p.secondary_category, p.size_qty, pp.unit_price_unit
                          FROM products p LEFT JOIN product_prices pp USING(product_id)""").df().drop_duplicates("product_id")
    names = con.execute("SELECT ingredient_id, canonical_name FROM ingredients").df().set_index("ingredient_id").canonical_name
    con.close()
    P = M.products.merge(meta, on="product_id", how="left")
    return M, P, names


def scores(M, P, i, idx, method, X=None):
    """Similarity of product i to products idx (same category)."""
    X = M.X if X is None else X
    n = X.shape[0]
    df = np.asarray(X.sum(axis=0)).ravel()
    idf = np.log((1 + n) / (1 + df)) + 1
    if method == "jaccard":
        inter = (X[idx] @ X[i].T).toarray().ravel()
        a, b = X[i].sum(), np.asarray(X[idx].sum(axis=1)).ravel()
        return inter / np.maximum(a + b - inter, 1)
    if method in ("tfidf_cosine", "composite"):
        A = S.l2_normalise(X @ sp.diags(idf))
        s = (A[idx] @ A[i].T).toarray().ravel()
        if method == "tfidf_cosine":
            return s
        same_t = (P.tertiary_category.values[idx] == P.tertiary_category.values[i]).astype(float)
        q, qi = P.size_qty.values[idx].astype(float), float(P.size_qty.values[i]) if pd.notna(P.size_qty.values[i]) else np.nan
        size = np.where(np.isnan(q) | np.isnan(qi), 0.5, np.clip(1 - np.abs(np.log(np.maximum(q, 1e-6) / max(qi, 1e-6))) / np.log(10), 0, 1))
        return 0.7 * s + 0.15 * same_t + 0.15 * size
    if method == "weighted_jaccard":
        W = X @ sp.diags(idf)
        wi = W[i].toarray().ravel()
        Wj = W[idx].toarray()
        return np.minimum(Wj, wi).sum(1) / np.maximum(np.maximum(Wj, wi).sum(1), 1e-12)
    if method == "rank_cosine":
        R = M.rank.copy(); R.data = 1.0 / np.log2(R.data + 1.0)
        if X is not M.X:
            R = R.multiply(X)
        A = S.l2_normalise(R @ sp.diags(idf))
        return (A[idx] @ A[i].T).toarray().ravel()
    raise ValueError(method)


def candidates(P, i):
    cat = P.harmonised_category.values[i]
    return np.where((P.harmonised_category.values == cat) & (P.brand_id.values != P.brand_id.values[i]))[0]


def topk(M, P, i, method, k=K, X=None):
    idx = candidates(P, i)
    s = scores(M, P, i, idx, method, X)
    o = np.argsort(-s, kind="stable")[:k]
    return idx[o], s[o]


def queries(P):
    rng = np.random.default_rng(SEED)
    big = P.harmonised_category.value_counts()
    big = big[big >= 40].index
    pool = P[P.harmonised_category.isin(big)]
    out = []
    for cat in rng.permutation(sorted(big)):
        g = pool[pool.harmonised_category == cat]
        out += list(rng.choice(g.index.values, size=min(2, len(g)), replace=False))
        if len(out) >= NQ:
            break
    return out[:NQ]


def top_ingredients(M, names, i, n=14):
    r = M.rank[i]
    o = np.argsort(r.data)[:n]
    return "; ".join(str(names.get(M.ingredients[j], M.ingredients[j])) for j in r.indices[o])


def pool():
    M, P, names = load()
    rows = []
    for qi in queries(P):
        hits = {}
        for m in METHODS:
            for j, _ in zip(*topk(M, P, qi, m)):
                hits.setdefault(j, []).append(m)
        for j in hits:
            rows.append(dict(query_id=P.product_id[qi], candidate_id=P.product_id[j], category=P.harmonised_category[qi],
                             query=f"{P.brand_name[qi]} | {P.product_name[qi]} | {P.tertiary_category[qi]}",
                             query_ingredients=top_ingredients(M, names, qi),
                             candidate=f"{P.brand_name[j]} | {P.product_name[j]} | {P.tertiary_category[j]}",
                             candidate_ingredients=top_ingredients(M, names, j)))
    d = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    d.insert(0, "pair_id", [f"R{i:04d}" for i in range(1, len(d) + 1)])
    for c in ["grade", "comment"]:
        d[c] = ""
    d.to_csv(AUD / "relevance_eval_pairs_BLIND_for_Nahian.csv", index=False)
    d.assign(label_source="AI review by Claude (not human)").to_csv(AUD / "relevance_eval_pairs_AI_REVIEW_by_Claude.csv", index=False)
    print(len(d), "pairs for", d.query_id.nunique(), "queries")


def dcg(g):
    return sum((2 ** x - 1) / np.log2(r + 2) for r, x in enumerate(g))


def evaluate(M, P, lab, X=None, subset=None):
    g = lab.set_index(["query_id", "candidate_id"]).grade
    pos = pd.Series(range(len(P)), index=P.product_id)
    res = {m: dict(p_any=[], p_strict=[], ndcg=[], recall=[]) for m in METHODS}
    for q in lab.query_id.unique():
        if subset is not None and q not in subset:
            continue
        qi = pos[q]
        rel_all = g.loc[q]
        n_rel = int((rel_all >= 1).sum())
        ideal = dcg(sorted(rel_all.values, reverse=True)[:K])
        for m in METHODS:
            ids = P.product_id.values[topk(M, P, qi, m, X=X)[0]]
            gr = [int(g.get((q, c), 0)) for c in ids]  # unpooled candidates (only under perturbation) count as 0
            res[m]["p_any"].append(np.mean([x >= 1 for x in gr]))
            res[m]["p_strict"].append(np.mean([x >= 2 for x in gr]))
            res[m]["ndcg"].append(dcg(gr) / ideal if ideal > 0 else np.nan)
            res[m]["recall"].append(sum(x >= 1 for x in gr) / n_rel if n_rel else np.nan)
    return {m: {k: round(float(np.nanmean(v)), 3) for k, v in r.items()} | {"queries": len(r["p_any"])} for m, r in res.items()}


def score(label_file=None):
    M, P, names = load()
    f = Path(label_file) if label_file else AUD / "relevance_eval_pairs_AI_REVIEW_by_Claude.csv"
    lab = pd.read_csv(f)
    if lab.grade.isna().any():
        raise ValueError("blank grades; scoring refused")
    lab["grade"] = lab.grade.astype(int)
    source = str(lab.label_source.iloc[0]) if "label_source" in lab else f.name
    out = {"label_source": source, "pairs": len(lab), "queries": int(lab.query_id.nunique()),
           "grade_counts": lab.grade.value_counts().sort_index().to_dict(), "main": evaluate(M, P, lab)}
    # bootstrap over queries for P@5 (any) differences vs jaccard
    rng = np.random.default_rng(SEED)
    per = {m: [] for m in METHODS}
    pos = pd.Series(range(len(P)), index=P.product_id)
    g = lab.set_index(["query_id", "candidate_id"]).grade
    qs = lab.query_id.unique()
    for q in qs:
        for m in METHODS:
            ids = P.product_id.values[topk(M, P, pos[q], m)[0]]
            per[m].append(np.mean([g.get((q, c), 0) >= 1 for c in ids]))
    per = {m: np.array(v) for m, v in per.items()}
    boot = {m: [] for m in METHODS}
    for _ in range(2000):
        s = rng.integers(0, len(qs), len(qs))
        for m in METHODS:
            boot[m].append(per[m][s].mean() - per["jaccard"][s].mean())
    out["p_any_diff_vs_jaccard_95ci"] = {m: [round(float(np.quantile(v, .025)), 3), round(float(np.quantile(v, .975)), 3)] for m, v in boot.items() if m != "jaccard"}
    # stability: overlap of top-5 sets under 10% random ingredient drop-out (10 draws)
    stab = {m: [] for m in METHODS}
    for d in range(10):
        r = np.random.default_rng(SEED + d)
        keep = r.random(M.X.shape[1]) >= 0.1
        Xd = M.X @ sp.diags(keep.astype(float))
        for q in qs:
            qi = pos[q]
            for m in METHODS:
                a = set(topk(M, P, qi, m)[0]); b = set(topk(M, P, qi, m, X=Xd)[0])
                stab[m].append(len(a & b) / len(a | b))
    out["stability_top5_jaccard_overlap"] = {m: round(float(np.mean(v)), 3) for m, v in stab.items()}
    # latency
    lat = {}
    for m in METHODS:
        t = time.perf_counter()
        for q in qs:
            topk(M, P, pos[q], m)
        lat[m] = round((time.perf_counter() - t) / len(qs) * 1000, 2)
    out["latency_ms_per_query"] = lat
    # list length sensitivity
    L = P.set_index("product_id").n_ingredients.loc[qs]
    cut = np.quantile(L, [1 / 3, 2 / 3])
    groups = {"short": set(L[L <= cut[0]].index), "medium": set(L[(L > cut[0]) & (L <= cut[1])].index), "long": set(L[L > cut[1]].index)}
    out["list_length_tertiles"] = {k: [float(x) for x in cut] for k in ["cutpoints"]}
    out["by_list_length"] = {k: {m: v["p_any"] for m, v in evaluate(M, P, lab, subset=s).items()} for k, s in groups.items()}
    # ubiquitous ingredients removed (used by 30%+ of products in the whole sample)
    df = np.asarray(M.X.sum(axis=0)).ravel() / M.X.shape[0]
    Xu = M.X @ sp.diags((df < 0.30).astype(float))
    out["ubiquitous_removed"] = {"ingredients_removed": int((df >= 0.30).sum()),
                                 "metrics": {m: v["p_any"] for m, v in evaluate(M, P, lab, X=Xu).items()}}
    out["notes"] = ("Grades from the named label source only. Pooled recall counts relevant items found by any method, so it "
                    "overstates true recall. Under perturbations, candidates outside the pool count as not relevant.")
    name = "relevance_eval_results_" + ("AI" if "AI" in source else "human") + ".json"
    (OUT / name).write_text(json.dumps(out, indent=1, default=str))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "pool":
        pool()
    else:
        print(json.dumps(score(sys.argv[2] if len(sys.argv) > 2 else None), indent=1, default=str))
