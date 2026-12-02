"""P5 human spot-check of the AI review (D43).

Draw: 40 rows from the engine 1.3 fresh sample, seed 20261205: 20 the AI marked correct, 20 it did not.
The sheet is blind: it shows no AI verdict. Score: agreement with the AI verdict (correct vs not correct),
overall (stratum-weighted to the AI's 255/45 split) and per stratum, with Cohen's kappa.
Gate (pre-registered): if Nahian disagrees with the AI on more than 4 of the 40 rows, the AI review cannot stand in for
human labels and P5 needs a full human review.
"""
import sys
import numpy as np
import pandas as pd

ROUNDS = {  # engine: (AI review, blind sheet, seed)
    "1.3": ("outputs/audit/P5_fresh_sample_engine_1_3_AI_REVIEW_by_Claude.csv", "outputs/audit/P5_spot_check_40_BLIND.csv", 20261205),
    "1.4": ("outputs/audit/P5_fresh_sample_engine_1_4_AI_REVIEW_by_Claude.csv", "outputs/audit/P5_spot_check_40_BLIND_engine_1_4.csv", 20270302),
}
AI, SHEET, SEED = ROUNDS["1.3"]
SHOW = ["row_id", "original_string", "engine_prediction", "mapping_method",
        "other_strings_with_same_canonical", "similar_canonical_names_possible_split"]


def draw(engine="1.3"):
    AI, SHEET, SEED = ROUNDS[engine]
    d = pd.read_csv(AI, dtype=str).fillna("")
    ok = d.human_verdict.eq("correct")
    rng = np.random.default_rng(SEED)
    pick = sorted(list(rng.choice(d.index[ok], 20, replace=False)) + list(rng.choice(d.index[~ok], 20, replace=False)))
    s = d.loc[pick, SHOW].sample(frac=1, random_state=SEED).reset_index(drop=True)
    for c in ["verdict", "correct_name_if_wrong", "comment"]:
        s[c] = ""
    s.to_csv(SHEET, index=False)
    return s


def score(path, engine="1.3"):
    AI = ROUNDS[engine][0]
    s = pd.read_csv(path, dtype=str).fillna("")
    v = s.verdict.str.strip().str.lower()
    if (v == "").any():
        raise ValueError(f"{int((v == '').sum())} rows have no verdict; scoring refused")
    a = pd.read_csv(AI, dtype=str).set_index("row_id").human_verdict.str.lower()
    h_ok = v.eq("correct").values
    a_ok = a.loc[s.row_id].eq("correct").values
    agree = h_ok == a_ok
    po = agree.mean()
    pe = h_ok.mean() * a_ok.mean() + (1 - h_ok.mean()) * (1 - a_ok.mean())
    share = pd.read_csv(AI, dtype=str).human_verdict.str.lower().eq("correct").mean()
    out = {"n": len(s), "disagreements": int((~agree).sum()),
           "agreement_raw": round(float(po), 3),
           "agreement_weighted_to_sample": round(float(agree[a_ok].mean() * share + agree[~a_ok].mean() * (1 - share)), 3),
           "agreement_when_AI_said_correct": round(float(agree[a_ok].mean()), 3),
           "agreement_when_AI_said_not_correct": round(float(agree[~a_ok].mean()), 3),
           "cohens_kappa": round(float((po - pe) / (1 - pe)), 3) if pe < 1 else None,
           "gate_passed": bool((~agree).sum() <= 4)}
    return out


if __name__ == "__main__":
    # usage: spot_check.py draw <engine> | spot_check.py score <sheet> <engine>
    if sys.argv[1] == "draw":
        print(draw(sys.argv[2]).shape)
    else:
        print(score(sys.argv[2], sys.argv[3]))
