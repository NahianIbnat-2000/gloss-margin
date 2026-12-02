import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/similarity")); sys.path.insert(0, str(ROOT / "research/networks"))
sys.path.insert(0, str(ROOT / "research/ingredients"))
import similarity as S  # noqa: E402
import graph as G  # noqa: E402
from evaluate_p5 import score, wilson  # noqa: E402

ENGINE_SHA = "8813f0337bd0eadc1f06e8e925669689713d10bca9bcb9e90c21ec5df9db16da"


def test_engine_frozen():
    assert hashlib.sha256((ROOT / "research/ingredients/engine.py").read_bytes()).hexdigest() == ENGINE_SHA


def toy():
    prods = pd.DataFrame(dict(product_id=["a", "b", "c", "d"], brand_id=[1, 1, 2, 3],
                              harmonised_category=["X", "X", "X", "Y"], n_ingredients=[3, 3, 2, 2]))
    pi = pd.DataFrame(dict(product_id=["a", "a", "a", "b", "b", "b", "c", "c", "d", "d"],
                           ingredient_id=["w", "g", "n", "w", "g", "s", "w", "z", "w", "g"],
                           r=[1, 2, 3, 1, 2, 3, 1, 2, 1, 2]))
    return S.from_long(prods, pi)


def test_jaccard_exact():
    M = toy()
    J = S.jaccard_block(M.X, np.arange(4))
    assert J[0, 1] == pytest.approx(2 / 4)   # {w,g,n} vs {w,g,s}
    assert J[0, 2] == pytest.approx(1 / 4)   # {w,g,n} vs {w,z}
    assert np.allclose(J, J.T) and np.allclose(np.diag(J), 1)


def test_cosine_bounds_and_symmetry():
    M = toy()
    for A in (S.tfidf(M), S.position_weighted(M)):
        C = S.cosine_block(A, np.arange(4))
        assert np.allclose(C, C.T) and np.all(C <= 1 + 1e-9) and np.all(C >= -1e-9)
        assert np.allclose(np.diag(C), 1)


def test_topk_excludes_self_and_respects_category():
    M = toy()
    t = S.topk(M, "jaccard", k=3)
    assert not (t.product_id == t.neighbour_id).any()
    assert set(t[t.product_id == "d"].neighbour_id) == set()  # only product in category Y
    assert list(t[t.product_id == "a"].neighbour_id)[0] == "b"


def test_topk_deterministic_and_brand_exclusion():
    M = toy()
    assert S.topk(M, "tfidf", 2).equals(S.topk(M, "tfidf", 2))
    t = S.topk(M, "jaccard", 3, exclude_same_brand=True)
    assert not t.same_brand.any()


def test_graph_union_and_mutual():
    nn = pd.DataFrame(dict(product_id=["a", "b", "c"], neighbour_id=["b", "a", "a"], rank=[1, 1, 1], similarity=[.5, .5, .2]))
    assert G.knn_graph(nn, 1).ecount() == 2
    assert G.knn_graph(nn, 1, mutual=True).ecount() == 1
    assert G.knn_graph(nn, 1, min_sim=0.3).ecount() == 1


def test_p5_scorer_refuses_blank_verdicts():
    df = pd.DataFrame(dict(human_verdict=["correct", ""], error_type=["", ""], occurrences_in_single_lists=[1, 1],
                           frequency_stratum=["rare (appears once)"] * 2, mapping_method=["exact-normalised"] * 2, unresolved_case=["", ""]))
    with pytest.raises(ValueError):
        score(df)


def test_wilson():
    lo, hi = wilson(95, 100)
    assert 0.88 < lo < 0.9 and 0.97 < hi < 0.99


def test_formula_family_collapse_removes_same_brand_identical_lists():
    db = ROOT / "data/processed/gloss_margin.duckdb"
    if not db.exists():
        pytest.skip("build first")
    M = S.load_matrix(collapse_families=True)
    assert M.products.formula_family_id.is_unique
    t = S.topk(M, "jaccard", 10)
    assert not ((t.similarity >= 0.999) & t.same_brand).any()


def test_engine_1_3_kept():
    assert hashlib.sha256((ROOT / "research/ingredients/engine_v1_3_frozen.py").read_bytes()).hexdigest() == "13a66e5373f925aa76889569c4b0394348f6ffc30baf0a67010de15eb21d8eff"
