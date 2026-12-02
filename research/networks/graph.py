"""Graph construction and community detection (Phase 3 infrastructure; exploratory until P5 passes)."""
from __future__ import annotations

import igraph as ig
import leidenalg
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score


def knn_graph(nn: pd.DataFrame, k: int, min_sim: float = 0.0, mutual: bool = False) -> ig.Graph:
    """Undirected graph from a top-k table. Union by default; mutual=True keeps only reciprocal neighbours."""
    e = nn[(nn["rank"] <= k) & (nn.similarity >= min_sim)][["product_id", "neighbour_id", "similarity"]]
    a = e.product_id.astype(str).values
    b = e.neighbour_id.astype(str).values
    key = pd.DataFrame({"u": np.minimum(a, b), "v": np.maximum(a, b), "w": e.similarity.values})
    cnt = key.groupby(["u", "v"]).w.agg(["max", "size"]).reset_index()
    if mutual:
        cnt = cnt[cnt["size"] == 2]
    nodes = sorted(set(nn.product_id.astype(str)) | set(nn.neighbour_id.astype(str)))
    g = ig.Graph()
    g.add_vertices(nodes)
    g.add_edges(list(zip(cnt.u, cnt.v)))
    g.es["weight"] = cnt["max"].tolist()
    return g


def leiden(g: ig.Graph, seed: int, resolution: float = 1.0) -> np.ndarray:
    part = leidenalg.find_partition(g, leidenalg.RBConfigurationVertexPartition, weights="weight",
                                    resolution_parameter=resolution, seed=seed)
    return np.array(part.membership)


def community_stability(g: ig.Graph, seeds=range(10), resolution: float = 1.0) -> dict:
    parts = [leiden(g, s, resolution) for s in seeds]
    aris = [adjusted_rand_score(parts[i], parts[j]) for i in range(len(parts)) for j in range(i + 1, len(parts))]
    return {"runs": len(parts), "mean_pairwise_ARI": float(np.mean(aris)), "min_pairwise_ARI": float(np.min(aris)),
            "communities_median": float(np.median([p.max() + 1 for p in parts]))}


def threshold_profile(nn: pd.DataFrame, k: int, thresholds) -> pd.DataFrame:
    rows = []
    for t in thresholds:
        g = knn_graph(nn, k, min_sim=t)
        comps = g.connected_components()
        sizes = sorted(comps.sizes(), reverse=True)
        rows.append(dict(k=k, min_similarity=t, edges=g.ecount(), isolated=int(sum(1 for d in g.degree() if d == 0)),
                         components=len(sizes), giant_component_share=sizes[0] / g.vcount() if sizes else 0))
    return pd.DataFrame(rows)
