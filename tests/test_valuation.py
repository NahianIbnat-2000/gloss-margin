import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/valuation"))
from relief_from_royalty import RfRInputs, implied_royalty, tab_factor, value  # noqa: E402


def test_flat_growth_matches_annuity():
    p = RfRInputs(base_revenue=100, royalty=0.1, discount=0.1, tax=0.0, life=10, g_first=0, g_long=0, fade_years=1)
    annuity = sum(10 / 1.1 ** t for t in range(1, 11))
    assert value(p) == pytest.approx(annuity)


def test_implied_royalty_round_trip():
    p = RfRInputs(base_revenue=450, royalty=0.07, discount=0.12)
    assert implied_royalty(value(p), p) == pytest.approx(0.07)


def test_tab_factor_above_one():
    assert 1.0 < tab_factor(0.12, 0.25) < 1.3
