import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/econometrics"))


def test_variance_decomposition_toy():
    import price_architect as P
    d = pd.DataFrame(dict(cat_unit=["a"] * 4, brand_id=[1, 1, 2, 2], lp=np.log([10, 10, 20, 20])))
    vd, _ = P.variance_decomposition(d)
    assert vd["between_brand_share"] == pytest.approx(1.0)


def test_outputs_consistent():
    f = ROOT / "outputs/tables/price_architect.json"
    if not f.exists():
        pytest.skip("run research/econometrics/price_architect.py first")
    r = json.loads(f.read_text())
    assert r["sample"]["sample_products"] >= 3000          # P8
    assert r["celebrity"]["founder_groups"] == 9            # Fenty Beauty + Fenty Skin = one founder group
    assert 0 <= r["celebrity"]["permutation_p_two_sided"] <= 1
