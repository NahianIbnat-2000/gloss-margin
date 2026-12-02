"""Score a completed P5 review sheet. Reads human verdicts only; never fills them in.

Metrics: overall accuracy, frequency-weighted accuracy, false-merge, false-split and unresolved rates, accuracy by
frequency stratum and for malformed/dropped strings, with 95% Wilson intervals (weighted accuracy: bootstrap).
'unverifiable' counts as not correct.
"""
import json
import sys

import numpy as np
import pandas as pd


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(c - h, 4), round(c + h, 4))


def rate(mask, base):
    k, n = int(mask[base].sum()), int(base.sum())
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "wilson95": wilson(k, n)}


def score(df, seed=0, B=2000):
    v = df.human_verdict.str.strip().str.lower()
    if (v == "").any() or v.isna().any():
        raise ValueError(f"{int((v.isna() | (v == '')).sum())} rows have no human verdict; scoring refused")
    ok = v.eq("correct")
    et = df.error_type.fillna("").str.strip().str.lower()
    allrows = pd.Series(True, index=df.index)
    w = df.occurrences_in_single_lists.astype(float)
    rng = np.random.default_rng(seed)
    boots = [np.average(ok.values[idx], weights=w.values[idx]) for idx in
             (rng.integers(0, len(df), len(df)) for _ in range(B))]
    out = {
        "overall_accuracy": rate(ok, allrows),
        "frequency_weighted_accuracy": {"rate": round(float(np.average(ok, weights=w)), 4),
                                        "bootstrap95": [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)]},
        "false_merge_rate": rate(et.eq("false_merge"), allrows),
        "false_split_rate": rate(et.eq("false_split"), allrows),
        "unresolved_or_unverifiable_rate": rate(v.eq("unverifiable") | df.unresolved_case.fillna("").str.lower().eq("yes"), allrows),
        "by_stratum": {s: rate(ok, df.frequency_stratum.eq(s)) for s in df.frequency_stratum.unique()},
        "malformed_or_dropped_strings": rate(ok, df.mapping_method.isin(["non-ingredient-text", "malformed"])),
        "error_types": et[~ok].value_counts().to_dict(),
    }
    return out


if __name__ == "__main__":
    print(json.dumps(score(pd.read_csv(sys.argv[1])), indent=2))
