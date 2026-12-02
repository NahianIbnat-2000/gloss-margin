# P5 ingredient-mapping validation protocol

Engine 1.2 (superseded) was frozen with SHA-256 (kept as `engine_v1_2_frozen.py`): `e5642629807a78486718402b2bbc8175552ce9e529f90482370dffa3facefa88`.
A test (`tests/test_phase3.py::test_engine_frozen`) fails if the file changes.

**Engine 1.3 is now frozen** (2026-12-02, after the AI-assisted review of the 1.2 sheet). SHA-256 of `research/ingredients/engine.py`: `13a66e5373f925aa76889569c4b0394348f6ffc30baf0a67010de15eb21d8eff`. Changes: commas inside chemical locants no longer split names ('1,2-hexanediol'); a lone locant written with a space is rejoined; rare strings that are exactly 2-3 frequent names without commas are split; conservative typo repair; long strings are dropped only when they read as prose. Colour identity stays at Colour Index number level (lakes and salts grouped), per D34.

## Samples
| Sample | Seed | Status | Use |
|---|---|---|---|
| Development sample A | 20261202 | used | built engine 1.1 rules |
| Development sample B | 777001 | used | scored 1.1 (held-out); 1.2 fixes written after seeing it, so its 1.2 score (95.3% / 99.3% weighted) is a **development-sample result** |
| Human review sheet | 51423 | delivered, awaiting Nahian's verdicts | first human-labelled estimate for 1.2 |
| AI-assisted review of the 1.2 sheet | 51423 | returned 2026-12-02; not a human check | informed engine 1.3 (development use only) |
| Fresh test sample for engine 1.3 | 20270115 (pre-registered before 1.3 existed) | **drawn after 1.3 was frozen**; `P5_fresh_sample_engine_1_3_seed20270115.csv`; awaiting human verdicts | the P5 test. No engine change may follow until it is scored |

Pre-registration commitment (SHA-256 of the design string): `31574389e7e30aaa970efb7d9e3f808ada348798db3126e61b55bf3c04eb4955`.
If any engine change follows the fresh-sample evaluation, the revised engine is scored on a further sample with a new seed, recorded here before drawing.

## Design of each sample
150 strings drawn uniformly from distinct strings in usable single lists, plus 150 drawn with probability proportional to occurrence (without replacement, excluding the first 150).

## Verdicts and metrics
Definitions are in `outputs/audit/P5_review_instructions.txt`. Scoring: `python research/ingredients/evaluate_p5.py <sheet.csv>`; it refuses to score a sheet with blank verdicts. "Unverifiable" counts as not correct.
Reported: overall accuracy (Wilson 95%), frequency-weighted accuracy (bootstrap 95%), false-merge rate, false-split rate, unresolved rate, accuracy for frequent (top decile), middle and rare (single occurrence) strings, accuracy on strings the engine dropped, and error-type counts.
False merges get extra attention: every false merge found is traced to every product pair it links.

## Pass rule (P5, unchanged)
Overall accuracy at least 95% on the fresh sample. In addition (reported, not a gate): weighted accuracy and the false-merge rate with intervals.

## References
EU CosIng (ec.europa.eu) is not reachable from the workspace. Colour Index numbers are taken only from the source strings. If CosIng is allowed later, mappings will be checked against INCI names.

## Overlap note
The fresh 1.3 sample shares 44 strings with the 1.2 review sheet (mostly very common strings such as glycerin, which an occurrence-weighted draw cannot avoid). P5 is scored on all 300 rows and, as a sensitivity check, on the 256 rows not seen before.

## Confirmation of the AI-assisted 1.2 review
`outputs/audit/P5_confirm_AI_verdicts_engine_1_2.csv`: 75 rows (all 45 rows not marked correct + 30 random correct rows, seed 20261204). your_decision = agree | disagree. This documents engine 1.2 only; it is not the P5 test.

## Amendment D43 (2026-12-02): AI review with human spot-check
Decided by Nahian before any spot-check verdict existed. The P5 labels for the engine 1.3 fresh sample are the AI review
(`P5_fresh_sample_engine_1_3_AI_REVIEW_by_Claude.csv`), checked by a blind human spot-check of 40 rows
(`P5_spot_check_40_BLIND.csv`, seed 20261205: 20 rows the AI marked correct, 20 it did not; no AI verdict shown).
Scoring: `python research/ingredients/spot_check.py <completed sheet>`. Reported: disagreements, agreement (raw, weighted to
the 255/45 split, and per stratum) and Cohen's kappa.
Gate, fixed before labelling: more than 4 disagreements in 40 means the AI review cannot stand in for human labels, and the
full 300 rows need human verdicts.
**The pass rule is unchanged** (overall accuracy at least 95%). On the AI labels engine 1.3 scores 85.0% (Wilson 80.5-88.6),
so P5 is **not passed** whatever the spot-check shows. The spot-check decides whether the 85.0% figure can be trusted.
Public wording: "checked by an AI review of 300 sampled names, with a blind human spot-check of 40".

## D44 (2026-12-02): D43 replaced
Nahian will label all 300 rows of `P5_fresh_sample_engine_1_3_seed20270115.csv`. Her labels are the P5 labels. The AI review is kept for comparison after she finishes, not before.

## Result for engine 1.3 (2 Dec 2026): NOT PASSED
Labels: human review by Nahian Ibnat, prepared with help from another AI tool (her description), `P5_fresh_sample_engine_1_3_HUMAN_REVIEW_final.csv`.
Changes by Claude at her request, logged per row in `revision_by_Claude`: 6 colour-lake rows set to correct under D34; 8 error codes renamed to the protocol vocabulary. The submitted file is kept unchanged as `..._as_submitted.csv`.
Overall 84.0% (252/300, Wilson 79.4-87.7). Weighted 99.8% (bootstrap 99.7-99.9). False merges 0. False splits 18.
By stratum: frequent 100% (129/129), middle 82.4% (84/102), rare 56.5% (39/69). Unverifiable 22.
Agreement with the separate AI review: 89.3% of verdicts.
Next: engine 1.4 targets false splits, broken fragments and non-ingredient strings; scored on a new sample with a new seed recorded here before drawing.

## Engine 1.4 (frozen 2026-12-02) and its test sample, pre-registered before drawing
Engine 1.4 SHA-256: `8813f0337bd0eadc1f06e8e925669689713d10bca9bcb9e90c21ec5df9db16da` (1.3 kept as `engine_v1_3_frozen.py`). Built from the errors in the 1.3 reviews (development use).
New rules (each logged as the mapping method): qualifier-stripped (usp, "sunscreen", "hydrator"...), gloss-key (binomial names that differ only in a common-name gloss, when the glosses agree or one is absent and the gloss names no extra plant part), slash-synonym, broken-bracket, label-prefix (shade labels such as "luna: talc"), follows-redirect; "(and)" and ";" lists split; shade lines, product names and 1-2 character codes dropped; typo repair widened to 8+ letters for very common targets, never editing the first 3 letters or substituting in the last 3.
Effect on the full data: 666 of 11,021 distinct strings (1,063 occurrences) change mapping; canonical ingredients fall from 8,680 to 8,108. Every change was listed and read; false merges found in drafts (lactobacillus/pomegranate, citronellal/citronellol, tocopheryl/tocopherol, green tea/white tea, "terpineol allergens") were blocked by rules and locked in `tests/test_engine_1_4.py`.
Development check, not a test: of the 48 non-correct rows in the 1.3 review, about 17 are now mapped as the reviewer asked.
Test design: `P5 engine 1.4 test | engine sha 8813f0337bd0eadc1f06e8e925669689713d10bca9bcb9e90c21ec5df9db16da | seed 20270301 | 150 distinct-uniform + 150 occurrence-weighted | pass: overall >= 0.95`. SHA-256 of that string: `fc80688b8ec5bce13c0e20f8fa1eede1d0316dc82182a0fd6461465bab504d52`.

## Engine 1.4 labels (D47, 2026-12-02): AI review plus blind human spot-check
Chosen by Nahian before any 1.4 verdict existed: the D43 design. AI review of all 300 rows: `P5_fresh_sample_engine_1_4_AI_REVIEW_by_Claude.csv`.
AI-review score (not yet checked): overall 86.7% (260/300, Wilson 82.4-90.1); weighted 99.7%; false merges 0; false splits 25; frequent 97.9%, middle 80.7%, rare 71.0%. Below the 95% pass rule.
Blind spot-check: `P5_spot_check_40_BLIND_engine_1_4.csv`, seed 20270302, 20 rows the AI marked correct and 20 it did not; no AI verdict shown. Score with `python research/ingredients/spot_check.py score <sheet> 1.4`. Gate as in D43: more than 4 disagreements in 40 means the AI review cannot stand in and the 300 rows need human labels.

## Result for engine 1.4 (2 Dec 2026): NOT PASSED
Spot-check by Nahian (AI-assisted, her description), `P5_spot_check_40_engine_1_4_REVIEWED_Nahian_AI_assisted.csv`: 4 disagreements in 40 (gate: at most 4), raw agreement 90%, weighted to the sample 93.7%, Cohen's kappa 0.80. The gate is met, so the AI review stands.
Overall 86.7% (260/300, Wilson 82.4-90.1). Pass rule 95%. With her verdicts on the 4 disputed rows: 87.3% (262/300). Not passed either way.
Error profile: 0 false merges; 25 false splits. False splits make two products look less alike than they are, so they bias similarity scores downward; they cannot create a false "dupe".
