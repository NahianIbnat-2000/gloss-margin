"""Build the P5 human review sheet for frozen engine 1.2 (same 300 rows as the sheet already delivered, seed 51423)."""
import difflib
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/ingredients"))
import engine as E  # noqa: E402

RULES = {
    "exact-normalised": "Lower-cased, punctuation and spacing normalised; strings with the same letters-and-digits key share one canonical name",
    "trailing-gloss-dropped": "Trailing parenthetical gloss removed (e.g. 'niacinamide (vitamin b3)' -> 'niacinamide'); kept when it names a plant part or form",
    "colour-index": "Colour Index number found in the string (CI nnnnn); canonical = that CI number",
    "colour-index-multi": "String names several CI numbers; one canonical row per pigment",
    "ci-name-dictionary": "Plain pigment name that pairs with one CI number in >=90% of its co-occurrences in this dataset (n>=3)",
    "language-synonym": "Fixed synonym list: water/aqua/eau; fragrance/parfum; flavor/aroma; mineral oil/paraffinum liquidum",
    "abbreviation-repair": "Fragment 'denat.' joined to 'alcohol denat'",
    "typo-repair": "Rare string (<=3 uses, 14+ letters, no digits) one edit away from a frequent name (100+ uses), edit not in the first 3 or last 3 letters",
    "concatenation-split": "Rare string that is exactly 2-3 frequent names (20+ uses each, each part 4+ letters) written without commas, or two names (5+ uses) joined by 'and'",
    "non-ingredient-text": "Dropped: shade numbers, marketing sentences, bare fragments ('oil', 'copolymer')",
    "malformed": "Dropped: punctuation-only, numeric-only or 1-2 character fragment",
    "qualifier-stripped": "Engine 1.4: grade or marketing word removed ('usp', 'sunscreen', 'hydrator', 'all natural blend of') and the rest is a known name",
    "gloss-key": "Engine 1.4: same botanical name and plant part as a frequent name, differing only in the common-name gloss in brackets",
    "slash-synonym": "Engine 1.4: every part of an 'a/b' string is the same known ingredient or a Latin/French translation of it",
    "broken-bracket": "Engine 1.4: stray ')' or unclosed '[' removed and the rest is a known name",
    "label-prefix": "Engine 1.4: shade or product label before ':' removed ('luna: talc' -> talc)",
    "follows-redirect": "Engine 1.4: same letters-and-digits key as a string that was redirected, so it follows it",
}


def main(seed: int | None = None, out_name: str | None = None, engine_version: str = "1.2 (frozen)"):
    """seed=None rebuilds the existing 1.2 sheet rows; a seed draws a fresh 150 + 150 sample."""
    d = pd.read_csv(ROOT / "data/raw/product_info.csv")
    occ = Counter(); prods = defaultdict(set)
    for pid, r in zip(d.product_id, d.ingredients):
        st, lists = E.parse_raw(r)
        if st == "single":
            for t in lists[0].tokens:
                occ[t] += 1; prods[t].add(pid)
    toks = list(occ.elements())
    m, groups = E.build_mapping(toks)
    by_canon = defaultdict(list)
    for t in occ:
        for c, _, _ in E.canonical_list(t, m):
            by_canon[c].append(t)
    canon_names = sorted(by_canon)
    if seed is None:
        old = pd.read_csv(ROOT / "outputs/audit/P5_human_review_sheet_engine_1_2.csv")
    else:
        import random
        rng = random.Random(seed)
        distinct = sorted(occ)
        a = rng.sample(distinct, 150); b = []
        while len(b) < 150:
            t = rng.choice(toks)
            if t not in a and t not in b:
                b.append(t)
        old = pd.DataFrame({"original_string": a + b, "sample_frame": ["distinct-uniform"] * 150 + ["occurrence-weighted"] * 150})
        old["raw_token"] = old.original_string; old["sample"] = old.sample_frame
    q90 = pd.Series(list(occ.values())).quantile(0.90)
    rows = []
    for i, r in old.iterrows():
        t = r.raw_token if "raw_token" in r else r.original_string
        cl = E.canonical_list(t, m)
        canon = " | ".join(c for c, _, _ in cl) or "(dropped)"
        meth = cl[0][1] if cl else m[t][1]
        same = [x for x in by_canon.get(cl[0][0], []) if x != t][:3] if cl else []
        near = difflib.get_close_matches(cl[0][0] if cl else t, canon_names, n=4, cutoff=0.85) if cl or True else []
        near = [x for x in near if not cl or x != cl[0][0]][:3]
        ci_ref = ", ".join(c for c, _, _ in cl if c.startswith("CI ")) or None
        rows.append(dict(
            row_id=f"P5-{i + 1:03d}", sample_frame=r["sample"] if "sample" in r else r["sample_frame"], sample_seed=seed or 51423, engine_version=engine_version,
            original_string=t, occurrences_in_single_lists=occ[t], products_using_string=len(prods[t]),
            frequency_stratum="frequent (top decile)" if occ[t] >= q90 else ("rare (appears once)" if occ[t] == 1 else "middle"),
            engine_prediction=canon, mapping_method=meth, mapping_rule=RULES.get(meth, ""),
            mapping_confidence=(cl[0][2] if cl else m[t][2]),
            reference_evidence=(f"CI number stated in source string: {ci_ref}" if ci_ref and meth.startswith("colour-index") else
                                ("CI pairing derived from this dataset" if meth == "ci-name-dictionary" else
                                 "none (EU CosIng not reachable from workspace)")),
            other_strings_with_same_canonical=" || ".join(same),
            similar_canonical_names_possible_split=" || ".join(near),
            human_verdict="", human_correct_canonical="", error_type="", reviewer_comment="", unresolved_case=""))
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "outputs/audit" / (out_name or "P5_human_review_sheet_engine_1_2.csv"), index=False)
    guide = """P5 review instructions (engine 1.2, frozen)

Fill one row at a time. Judge the mapping, not the product.
human_verdict: correct | incorrect | unverifiable
  - correct: the string is one real ingredient (or a pigment list correctly expanded) AND engine_prediction is its right identity.
  - incorrect: anything else. Then fill error_type.
  - unverifiable: you cannot tell from the string and references. Unverifiable counts as NOT correct in the accuracy rate.
error_type (if incorrect): false_merge | false_split | wrong_parse | should_drop | wrongly_dropped | other
  - false_merge: engine_prediction joins this string to a DIFFERENT ingredient (check other_strings_with_same_canonical).
  - false_split: engine_prediction is a separate name for an ingredient that already has another canonical (check similar_canonical_names_possible_split).
  - wrong_parse: the string itself is two ingredients joined, or a cut fragment.
  - should_drop: not an ingredient (marketing text, shade) but kept.
  - wrongly_dropped: a real ingredient that the engine dropped.
human_correct_canonical: the right name, if you know it.
unresolved_case: yes if you want it discussed.
"""
    (ROOT / "outputs/audit/P5_review_instructions.txt").write_text(guide)
    print(out.frequency_stratum.value_counts(), out.mapping_method.value_counts(), sep="\n")


if __name__ == "__main__":
    import sys as _s
    if len(_s.argv) > 1:
        main(seed=int(_s.argv[1]), out_name=_s.argv[2], engine_version=_s.argv[3])
    else:
        main()
