"""Export precomputed data for the interactive explorers (02 Dupe Economy, 03 Beauty Network). EXPLORATORY (D49, D54).

Writes docs/data/:
  products.json      product records for the collapsed similarity sample (ingredient id lists, prices, sizes)
  ingredients.json   canonical ingredient names and use counts
  neighbours.json    top-10 cross-brand, same-category neighbours per product under three measures
  thresholds.json    pair counts and price-gap statistics at 20 Jaccard thresholds (both denominators)
  variants.json      ingredient inspector: original string -> canonical, rule, confidence, uses, review status
  network.json       brand map (with verified operating group overlay and the product pairs behind each edge)
                     and product-level kNN graphs for the stable categories
All values come from the database and research outputs; nothing is typed by hand.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import igraph as ig
import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/similarity"))
sys.path.insert(0, str(ROOT / "research/networks"))
import similarity as S  # noqa: E402
import dupe_economy as D  # noqa: E402
import graph as G  # noqa: E402

OUT = ROOT / "docs/data"
K = 10


def r3(x):
    return None if x is None or pd.isna(x) or not np.isfinite(float(x)) else round(float(x), 3)


def dump(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False))
    return (OUT / name).stat().st_size


def main():
    M = S.load_matrix(collapse_families=True)
    P = M.products.reset_index(drop=True)
    con = duckdb.connect(str(S.DB), read_only=True)
    info = con.execute("""SELECT p.product_id, p.size, p.size_qty, p.size_unit, p.tertiary_category, p.formula_family_size,
                                 pp.listed_price, pp.unit_price_per_100, pp.unit_price_unit, p.in_unit_price_sample
                          FROM products p LEFT JOIN product_prices pp USING(product_id)""").df().drop_duplicates("product_id").set_index("product_id")
    names = con.execute("SELECT ingredient_id, canonical_name FROM ingredients").df().set_index("ingredient_id").canonical_name
    variants = con.execute("""SELECT v.original_name, v.ingredient_id, i.canonical_name, v.mapping_method, v.mapping_confidence,
                                     v.manual_verification_status, COUNT(DISTINCT pi.product_id) AS uses
                              FROM ingredient_variants v JOIN ingredients i USING(ingredient_id)
                              LEFT JOIN product_ingredients pi ON pi.original_name = v.original_name
                              GROUP BY ALL ORDER BY uses DESC, v.original_name, i.canonical_name""").df()
    own = con.execute("""SELECT b.brand_name, o.operating_group, o.relationship_type, o.evidence_level
                         FROM ownership_history o JOIN brands b USING(brand_id) WHERE o.valid_at_snapshot""").df()
    con.close()

    # ingredient index used by the web page
    ing_ids = list(M.ingredients)
    df = M.df
    ingredients = [{"n": str(names.get(i, i)), "u": int(df[j])} for j, i in enumerate(ing_ids)]
    products = []
    for r, row in P.iterrows():
        x = info.loc[row.product_id]
        order = M.rank[r]
        idx = order.indices[np.argsort(order.data)]
        products.append({"id": row.product_id, "b": row.brand_name, "n": row.product_name, "c": row.harmonised_category if isinstance(row.harmonised_category, str) else "Uncategorised",
                         "t": x.tertiary_category if isinstance(x.tertiary_category, str) else None, "s": x["size"] if isinstance(x["size"], str) else None,
                         "p": r3(x.listed_price), "u": r3(x.unit_price_per_100) if bool(x.in_unit_price_sample) else None,
                         "uu": x.unit_price_unit if bool(x.in_unit_price_sample) and isinstance(x.unit_price_unit, str) else None,
                         "f": int(row.formula_family_size), "i": [int(j) for j in idx]})
    sizes = {"products.json": dump("products.json", products), "ingredients.json": dump("ingredients.json", ingredients)}

    # neighbours under three measures
    A_tfidf = S.tfidf(M)
    R = M.rank.copy(); R.data = 1.0 / np.log2(R.data + 1.0)
    n = M.X.shape[0]
    A_rank = S.l2_normalise(R @ sp.diags(np.log((1 + n) / (1 + M.df)) + 1))
    nb = {}
    brand = P.brand_id.values
    for cat, idx in P.groupby("harmonised_category").indices.items():
        X = M.X[idx]
        inter = (X @ X.T).toarray()
        sz = np.asarray(X.sum(axis=1)).ravel()
        J = inter / np.maximum(sz[:, None] + sz[None, :] - inter, 1)
        T = (A_tfidf[idx] @ A_tfidf[idx].T).toarray()
        Rk = (A_rank[idx] @ A_rank[idx].T).toarray()
        for a, i in enumerate(idx):
            mask = brand[idx] != brand[i]
            rec = {}
            for key, Mx in (("j", J), ("t", T), ("r", Rk)):
                s = np.where(mask, Mx[a], -1)
                o = [b for b in np.argsort(-s)[:K] if s[b] > 0]
                rec[key] = [[int(idx[b]), round(float(s[b]), 3), round(float(J[a, b]), 3)] for b in o]
            nb[int(i)] = rec
    sizes["neighbours.json"] = dump("neighbours.json", nb)

    # threshold explorer
    pairs = D.all_pairs(M)
    priced = D.add_prices(pairs, D.prices())
    th = []
    for t in np.round(np.arange(0.05, 1.0001, 0.05), 2):
        x = priced[priced.jaccard >= t]
        th.append({"t": float(t), "all": int((pairs.jaccard >= t).sum()), "priced": int(len(x)),
                   "med": r3(x.ratio.median()) if len(x) else None, "ge2": r3((x.ratio >= 2).mean()) if len(x) else None,
                   "cats": int(x.category.nunique())})
    base = {"all_pairs": int(len(pairs)), "priced_pairs": int(len(priced)), "med": r3(priced.ratio.median()),
            "ge2": r3((priced.ratio >= 2).mean())}
    sizes["thresholds.json"] = dump("thresholds.json", {"base": base, "rows": th})

    # ingredient inspector
    v = variants.rename(columns={"original_name": "o", "canonical_name": "c", "mapping_method": "m", "mapping_confidence": "k",
                                 "manual_verification_status": "s", "uses": "u"})[["o", "c", "m", "k", "s", "u"]]
    sizes["variants.json"] = dump("variants.json", v.to_dict("records"))

    # network: brand map with overlay and edge evidence; product graphs for stable categories
    bn = json.load(open(ROOT / "outputs/tables/beauty_network.json"))
    close = pairs[pairs.jaccard >= 0.5]
    meta = P.assign(product_id=P.product_id.astype(str)).set_index("product_id")
    ev = {}
    for r in close.itertuples():
        u, w = meta.at[r.a, "brand_name"], meta.at[r.b, "brand_name"]
        key = "|".join(sorted([u, w]))
        a, b = (r.a, r.b) if u <= w else (r.b, r.a)
        ev.setdefault(key, []).append([meta.at[a, "product_name"], meta.at[b, "product_name"], r.category, round(float(r.jaccard), 3)])
    grp = own.set_index("brand_name")
    counts = P.brand_name.value_counts()
    nodes = []
    for nd in bn["brand_map"]["nodes"]:
        g = grp.loc[nd["name"]] if nd["name"] in grp.index else None
        rel = g.relationship_type if g is not None else None
        nodes.append({**nd, "group": (g.operating_group if g is not None and isinstance(g.operating_group, str) else None),
                      "rel": rel, "sample_products": int(counts.get(nd["name"], 0)),
                      "links_per_10": round(10 * nd["degree"] / max(int(counts.get(nd["name"], 1)), 1), 2)})
    edges = [{**e, "pairs": ev.get("|".join(sorted([e["u"], e["v"]])), [])} for e in bn["brand_map"]["edges"]]
    stable = {s["category"]: s for s in bn["stability"]}
    prod_graphs = {}
    nn = S.topk(M, "jaccard", k=10, within="harmonised_category")
    for cat, s in stable.items():
        ids = set(P.product_id[P.harmonised_category == cat].astype(str))
        sub = nn[nn.product_id.astype(str).isin(ids)]
        g = G.knn_graph(sub, 10)
        memb = G.leiden(g, 0, 1.0) if s["reported"] else np.full(g.vcount(), -1)
        import random; random.seed(7); ig.set_random_number_generator(random)  # deterministic layout
        lay = g.layout_fruchterman_reingold(weights=[max(w, 1e-3) for w in g.es["weight"]], niter=1500, seed=np.random.default_rng(3).random((g.vcount(), 2)).tolist())
        xy = np.array(lay.coords); xy = (xy - xy.min(0)) / np.maximum(np.ptp(xy, axis=0), 1e-9)
        prod_graphs[cat] = {"ari": round(s["mean_pairwise_ARI"], 3), "stable": bool(s["reported"]),
                            "nodes": [{"id": g.vs[i]["name"], "b": meta.at[g.vs[i]["name"], "brand_name"],
                                       "n": meta.at[g.vs[i]["name"], "product_name"], "x": round(float(xy[i, 0]), 4),
                                       "y": round(float(xy[i, 1]), 4), "c": int(memb[i])} for i in range(g.vcount())],
                            "edges": [[e.source, e.target, round(float(e["weight"]), 3)] for e in g.es]}
    net = {"brand": {"nodes": nodes, "edges": edges, "totals": {k: bn["brand_map"][k] for k in ("brands_total", "brands_linked", "links", "pairs")}},
           "stability": [{"c": s["category"], "a": round(s["mean_pairwise_ARI"], 3), "n": s["nodes"], "r": bool(s["reported"])} for s in bn["stability"]],
           "products": prod_graphs}
    sizes["network.json"] = dump("network.json", net)
    print({k: f"{v / 1024:.0f} KB" for k, v in sizes.items()})


if __name__ == "__main__":
    main()
