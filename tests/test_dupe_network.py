import json
from pathlib import Path
import pandas as pd

T = Path("outputs/tables")


def test_dupe_outputs_are_flagged_and_consistent():
    d = json.load(open(T / "dupe_economy.json"))
    assert d["status"].startswith("EXPLORATORY")
    m = d["main"]
    assert m["jaccard>=0.5"]["pairs"] >= m["jaccard>=0.7"]["pairs"] >= m["jaccard>=0.9"]["pairs"]
    p = pd.read_csv(T / "dupe_close_pairs.csv")
    assert (p.ratio >= 1).all() and (p.jaccard >= 0.7).all() and (p.brand_name_a != p.brand_name_b).all()
    assert (p.harmonised_category_a == p.harmonised_category_b).all()


def test_network_respects_stability_gate():
    r = json.load(open(T / "beauty_network.json"))
    assert r["status"].startswith("EXPLORATORY")
    ok = {s["category"] for s in r["stability"] if s["mean_pairwise_ARI"] >= 0.8}
    assert {c["category"] for c in r["clusters"]} <= ok
