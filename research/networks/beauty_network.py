"""03 Beauty Network. EXPLORATORY (D49): P5 not passed (engine 1.4: 86.7% vs 95%; 0 false merges).

Two views, both descriptive:
1. Formula clusters within a category: product kNN graph (k=10 Jaccard neighbours, same category, families collapsed),
   Leiden communities (resolution 1.0). Reported only where mean pairwise ARI across 10 seeds is at least 0.8
   (rule fixed in the Phase 3 protocol). For each reported cluster: size, brands, and the ingredients that most set it
   apart (share in cluster minus share in category).
2. Brand overlap map: brands linked when they have at least one cross-brand product pair in the same category with
   Jaccard >= 0.5. Edge weight = number of such pairs.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import igraph as ig
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/similarity"))
sys.path.insert(0, str(ROOT / "research/networks"))
import similarity as S  # noqa: E402
import graph as G  # noqa: E402
import dupe_economy as D  # noqa: E402

OUT = ROOT / "outputs/tables"
MIN_NODES, ARI_GATE, K = 60, 0.8, 10


def ingredient_names():
    import duckdb
    con = duckdb.connect(str(S.DB), read_only=True)
    n = con.execute("SELECT ingredient_id, canonical_name FROM ingredients").df().set_index("ingredient_id").canonical_name
    con.close()
    return n


def clusters(M: S.IngredientMatrix, names) -> tuple[list, list]:
    nn = S.topk(M, "jaccard", k=K, within="harmonised_category")
    P = M.products.assign(product_id=M.products.product_id.astype(str)).set_index("product_id")
    pos = pd.Series(range(len(P)), index=P.index)
    stab, found = [], []
    for cat, ids in P.groupby("harmonised_category").groups.items():
        if len(ids) < MIN_NODES:
            continue
        sub = nn[nn.product_id.astype(str).isin(ids)]
        g = G.knn_graph(sub, K)
        st = G.community_stability(g, range(10), 1.0)
        st.update(category=cat, nodes=g.vcount(), reported=st["mean_pairwise_ARI"] >= ARI_GATE)
        stab.append(st)
        if not st["reported"]:
            continue
        memb = G.leiden(g, 0, 1.0)
        rows = pos[g.vs["name"]].values
        Xc = M.X[rows]
        base = np.asarray(Xc.mean(axis=0)).ravel()
        for c in np.unique(memb):
            m = memb == c
            if m.sum() < 5:
                continue
            share = np.asarray(Xc[m].mean(axis=0)).ravel()
            lift = share - base
            top = np.argsort(-lift)[:5]
            brands = P.loc[np.array(g.vs["name"])[m], "brand_name"]
            found.append(dict(category=cat, cluster=int(c), products=int(m.sum()), brands=int(brands.nunique()),
                              top_brands=brands.value_counts().head(4).index.tolist(),
                              defining_ingredients=[dict(name=str(names.get(M.ingredients[j], M.ingredients[j])),
                                                         share_in_cluster=round(float(share[j]), 2),
                                                         share_in_category=round(float(base[j]), 2)) for j in top]))
    return stab, found


def brand_map(M: S.IngredientMatrix) -> dict:
    pairs = D.all_pairs(M)
    close = pairs[pairs.jaccard >= 0.5]
    b = M.products.set_index("product_id").brand_name
    e = pd.DataFrame({"u": b.loc[close.a].values, "v": b.loc[close.b].values})
    e[["u", "v"]] = np.sort(e[["u", "v"]].values, axis=1)
    e = e.groupby(["u", "v"]).size().rename("w").reset_index()
    nodes = sorted(set(e.u) | set(e.v))
    g = ig.Graph()
    g.add_vertices(nodes)
    g.add_edges(list(zip(e.u, e.v)))
    g.es["weight"] = e.w.tolist()
    import random; random.seed(7); ig.set_random_number_generator(random)  # deterministic layout
    lay = g.layout_fruchterman_reingold(weights="weight", niter=2000, seed=np.random.default_rng(7).random((len(nodes), 2)).tolist())
    xy = np.array(lay.coords)
    xy = (xy - xy.min(0)) / np.maximum(np.ptp(xy, axis=0), 1e-9)
    comp = g.connected_components()
    n_products = M.products.brand_name.value_counts()
    return {"brands_total": int(M.products.brand_name.nunique()), "brands_linked": len(nodes), "links": int(len(e)),
            "pairs": int(len(close)), "components": len(comp), "largest_component": max(comp.sizes()),
            "nodes": [dict(name=n, x=round(float(xy[i, 0]), 4), y=round(float(xy[i, 1]), 4), degree=int(g.degree(i)),
                           pairs=int(g.strength(i, weights="weight")), products=int(n_products.get(n, 0))) for i, n in enumerate(nodes)],
            "edges": [dict(u=r.u, v=r.v, w=int(r.w)) for r in e.itertuples()],
            "top_brands_by_links": e.melt(id_vars="w", value_vars=["u", "v"]).groupby("value").w.agg(["size", "sum"])
            .sort_values(["size", "sum"], ascending=False).head(10).reset_index().rename(columns={"value": "brand", "size": "linked_brands", "sum": "pairs"}).to_dict("records")}


def main():
    M = S.load_matrix(collapse_families=True)
    stab, found = clusters(M, ingredient_names())
    res = {"status": D.STATUS, "k": K, "ari_gate": ARI_GATE, "min_nodes": MIN_NODES,
           "stability": stab, "categories_tested": len(stab), "categories_reported": sum(s["reported"] for s in stab),
           "clusters": found, "brand_map": brand_map(M)}
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(OUT / "beauty_network.json", "w"), indent=1, default=str)
    return res


if __name__ == "__main__":
    r = main()
    for s in sorted(r["stability"], key=lambda s: -s["mean_pairwise_ARI"]):
        print(f"{s['category']:28s} n={s['nodes']:4d} ARI={s['mean_pairwise_ARI']:.3f} comm={s['communities_median']:.0f} {'REPORT' if s['reported'] else ''}")
    bm = r["brand_map"]
    print({k: v for k, v in bm.items() if k not in ("nodes", "edges")})
    print(len(r["clusters"]))
