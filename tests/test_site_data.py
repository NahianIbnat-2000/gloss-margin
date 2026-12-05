"""Integrity checks on the data behind the explorers and on the corrected headline numbers (D54-D57)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D, T = ROOT / "docs/data", ROOT / "outputs/tables"
j = lambda p: json.loads(p.read_text())


def test_denominators_consistent():
    de, th = j(T / "dupe_economy.json"), j(D / "thresholds.json")
    r7 = next(r for r in th["rows"] if r["t"] == 0.7)
    assert r7["all"] == de["all_pairs_counts"]["jaccard>=0.7"] == 71
    assert r7["priced"] == de["main"]["jaccard>=0.7"]["pairs"] == 45
    assert th["base"]["all_pairs"] == de["cross_brand_pairs_all"]
    assert th["base"]["priced_pairs"] == de["cross_brand_pairs_with_comparable_unit_price"]


def test_neighbours_are_cross_brand_same_category():
    P, N = j(D / "products.json"), j(D / "neighbours.json")
    for i in list(N)[:400]:
        a = P[int(i)]
        for m in ("j", "t", "r"):
            for k, score, jac in N[i][m]:
                b = P[k]
                assert b["b"] != a["b"] and b["c"] == a["c"]
                assert 0 < score <= 1 and 0 <= jac <= 1
        js = [x[1] for x in N[i]["j"]]
        assert js == sorted(js, reverse=True)


def test_error_direction_moves_both_ways():
    ed = j(T / "error_direction.json")
    assert ed["no_optional"]["new_close_pairs"] > 0 and ed["no_optional"]["base_close_pairs_lost"] > 0


def test_relevance_labels_disclosed_as_ai():
    r = j(T / "relevance_eval_results_AI.json")
    assert "AI" in r["label_source"] and "not human" in r["label_source"]
    assert r["pairs"] == sum(r["grade_counts"].values())


def test_network_edges_trace_to_pairs():
    n = j(D / "network.json")
    assert all(len(e["pairs"]) == e["w"] for e in n["brand"]["edges"])
    assert sum(s["r"] for s in n["stability"]) == 3


def test_no_withdrawn_claims_on_site():
    bad = ["lower bound", "can only hide", "not invented", "formula types", "formula groups", "took $74m back"]
    for f in (ROOT / "docs").glob("*.html"):
        t = f.read_text().lower()
        if "a claim was withdrawn" in t:  # the fine print quotes the withdrawn claim on purpose
            a = t.index("a claim was withdrawn"); t = t[:a] + t[t.index("</li>", a):]
        for b in bad:
            assert b.lower() not in t, (f.name, b)
