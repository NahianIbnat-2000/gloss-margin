import sys, pandas as pd, pytest
sys.path.insert(0, "research/ingredients")
import spot_check as sc

def test_sheet_is_blind_and_balanced():
    s = pd.read_csv(sc.SHEET, dtype=str)
    assert len(s) == 40 and not {"human_verdict", "AI_verdict", "review_type"} & set(s.columns)
    a = pd.read_csv(sc.AI, dtype=str).set_index("row_id").human_verdict
    assert (a.loc[s.row_id] == "correct").sum() == 20

def test_blank_refused(tmp_path):
    p = tmp_path / "x.csv"; pd.read_csv(sc.SHEET, dtype=str).to_csv(p, index=False)
    with pytest.raises(ValueError):
        sc.score(p)
