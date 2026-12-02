"""Product-ingredient matrices and similarity (Phase 3 infrastructure).

Status: infrastructure. Results computed with these functions are EXPLORATORY until P5 passes; they must not be
published as validated similarity findings, production nearest-neighbour rankings or graph conclusions.

Matrices are built from list 0 of each product in the similarity sample (single usable list, comparable category,
fragrance excluded). Rows = products, columns = canonical ingredients.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data/processed/gloss_margin.duckdb"


@dataclass
class IngredientMatrix:
    X: sp.csr_matrix            # binary presence
    rank: sp.csr_matrix         # disclosed order (1 = first) where present
    products: pd.DataFrame      # row metadata, aligned with X
    ingredients: pd.Index       # column ids

    @property
    def df(self) -> np.ndarray:  # document frequency per ingredient
        return np.asarray(self.X.sum(axis=0)).ravel()


def load_matrix(sample_flag: str = "in_similarity_sample", db: Path = DB, collapse_families: bool = False) -> IngredientMatrix:
    """collapse_families=True keeps one representative per formula family (same brand, identical ingredient set), D31."""
    con = duckdb.connect(str(db), read_only=True)
    extra = " AND is_family_representative" if collapse_families else ""
    prods = con.execute(f"""SELECT product_id, brand_id, brand_name, product_name, harmonised_category, comparison_category,
                            n_ingredients, duplicate_observation, formula_family_id, formula_family_size
                            FROM products WHERE {sample_flag}{extra} ORDER BY product_id""").df()
    pi = con.execute(f"""SELECT pi.product_id, pi.ingredient_id, MIN(pi.disclosed_order) AS r
                         FROM product_ingredients pi JOIN products p USING(product_id)
                         WHERE p.{sample_flag}{extra.replace('is_', 'p.is_')} AND pi.list_index = 0 GROUP BY 1, 2""").df()
    con.close()
    return from_long(prods, pi)


def from_long(prods: pd.DataFrame, pi: pd.DataFrame) -> IngredientMatrix:
    prods = prods.reset_index(drop=True)
    row = pd.Series(range(len(prods)), index=prods.product_id)
    cols = pd.Index(sorted(pi.ingredient_id.unique()))
    col = pd.Series(range(len(cols)), index=cols)
    pi = pi[pi.product_id.isin(row.index)]
    r, c = row[pi.product_id].values, col[pi.ingredient_id].values
    shape = (len(prods), len(cols))
    X = sp.csr_matrix((np.ones(len(pi)), (r, c)), shape=shape)
    R = sp.csr_matrix((pi.r.values.astype(float), (r, c)), shape=shape)
    return IngredientMatrix(X, R, prods, cols)


# ---------------- weightings
def tfidf(M: IngredientMatrix, smooth: bool = True) -> sp.csr_matrix:
    n = M.X.shape[0]
    idf = np.log((1 + n) / (1 + M.df)) + 1 if smooth else np.log(n / np.maximum(M.df, 1))
    return l2_normalise(M.X @ sp.diags(idf))


def position_weighted(M: IngredientMatrix, idf: bool = True) -> sp.csr_matrix:
    """Weight = 1 / log2(rank + 1): earlier-listed (higher concentration, by labelling rules) ingredients count more.
    Labelling order is only informative above about 1% concentration, so this is an experiment, not a default."""
    W = M.rank.copy()
    W.data = 1.0 / np.log2(W.data + 1.0)
    if idf:
        n = M.X.shape[0]
        W = W @ sp.diags(np.log((1 + n) / (1 + M.df)) + 1)
    return l2_normalise(W)


def l2_normalise(A: sp.csr_matrix) -> sp.csr_matrix:
    norms = np.sqrt(np.asarray(A.multiply(A).sum(axis=1)).ravel())
    norms[norms == 0] = 1.0
    return sp.csr_matrix(sp.diags(1.0 / norms) @ A)


# ---------------- pairwise similarity
def jaccard_block(X: sp.csr_matrix, rows: np.ndarray) -> np.ndarray:
    """Dense Jaccard between X[rows] and all rows of X (binary matrices)."""
    inter = (X[rows] @ X.T).toarray()
    size = np.asarray(X.sum(axis=1)).ravel()
    union = size[rows][:, None] + size[None, :] - inter
    with np.errstate(divide="ignore", invalid="ignore"):
        J = np.where(union > 0, inter / union, 0.0)
    return J


def cosine_block(A: sp.csr_matrix, rows: np.ndarray) -> np.ndarray:
    return (A[rows] @ A.T).toarray()


def topk(M: IngredientMatrix, method: str = "jaccard", k: int = 10, within: str | None = "harmonised_category",
         block: int = 512, A: sp.csr_matrix | None = None, exclude_same_brand: bool = False) -> pd.DataFrame:
    """k nearest neighbours for every product. Self-pairs are always excluded. Ties broken by product_id."""
    n = M.X.shape[0]
    if method != "jaccard" and A is None:
        A = tfidf(M) if method == "tfidf" else position_weighted(M)
    grp = M.products[within].astype(str).to_numpy(dtype=object) if within else np.zeros(n)
    brand = M.products.brand_id.to_numpy()
    pid = M.products.product_id.astype(str).to_numpy(dtype=object)
    out = []
    for s in range(0, n, block):
        rows = np.arange(s, min(n, s + block))
        S = jaccard_block(M.X, rows) if method == "jaccard" else cosine_block(A, rows)
        S[np.arange(len(rows)), rows] = -np.inf
        if within:
            S[grp[rows][:, None] != grp[None, :]] = -np.inf
        if exclude_same_brand:
            S[brand[rows][:, None] == brand[None, :]] = -np.inf
        kk = min(k, n - 1)
        idx = np.argpartition(-S, kk, axis=1)[:, :kk]
        for i, r in enumerate(rows):
            cand = idx[i][np.isfinite(S[i, idx[i]])]
            order = sorted(cand, key=lambda j: (-S[i, j], pid[j]))
            for rank, j in enumerate(order, 1):
                out.append((pid[r], pid[j], rank, float(S[i, j]), brand[r] == brand[j]))
    return pd.DataFrame(out, columns=["product_id", "neighbour_id", "rank", "similarity", "same_brand"]).assign(method=method)
