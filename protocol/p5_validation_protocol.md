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
