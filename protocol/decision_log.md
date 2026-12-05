# Gloss Margin: Research Decision Log

Each entry: date, decision, who decided, reason, what it changes, where it is implemented. Entries are append-only; a reversal is a new entry.

| # | Date | Decision | Decided by | Status |
|---|------|----------|------------|--------|
| D01 | 2026-12-02 | Feasibility thresholds P1 to P8 frozen before any result | Claude (proposed), Nahian (approved) | Frozen. `protocol/00_feasibility_thresholds.md` |
| D02 | 2026-12-02 | Kardashian-Jenner brands are a corporate case study only (P1 NO-GO: 0 products in the Sephora file) | Evidence | Applied |
| D03 | 2026-12-02 | Visual identity Option A: Gloss Pink #C91845, Editorial Ivory #FFF8EF, Ink Black #171717, Lip Tint #F5B8CB, Chrome #C7CBD1, Capital Green #28543C. Chrome used only for cosmetic-inspired graphics, editorial details and product visuals | Nahian | Approved. To apply in `frontend/` (Phase 6) |
| D04 | 2026-12-02 | Fragrance excluded from ingredient similarity, nearest-neighbour matching, The Dupe Economy, primary similarity networks and similarity-dependent hedonic specifications | Nahian | Approved. Implemented as flag `in_similarity_sample` |
| D05 | 2026-12-02 | Fragrance retained in raw data and eligible for ownership, acquisition, intangible-asset and case-study work, and separately labelled descriptive statistics | Nahian | Approved |
| D06 | 2026-12-02 | Fragrance exclusion is not applied to unrelated modules (ownership, HHI by owner, finance) | Nahian | Approved. Only similarity-dependent flags exclude it |
| D07 | 2026-12-02 | Primary similarity sample uses products with one ingredient list of at least 5 tokens; multi-list (shade or kit) products are excluded from the primary sample and kept for a robustness check | Claude (default) | **Applied pending Nahian's objection** |
| D08 | 2026-12-02 | Fenty Beauty and Fenty Skin form one founder cluster for inference | Claude (default) | **Applied pending Nahian's objection** |
| D09 | 2026-12-02 | Snapshot date recorded as 2023-03 (month only). Exact day unknown; prices are a single cross-section, not a panel | Evidence (dataset description) | Applied |
| D10 | 2026-12-02 | Ingredient mapping is deterministic per string. No cross-string chaining (union-find removed after it merged water, titanium dioxide and glycerin into one 792-member cluster) | Claude | Applied. `research/ingredients/engine.py` |
| D11 | 2026-12-02 | "aroma" mapped to flavour, not fragrance (INCI usage) | Claude | Applied |
| D12 | 2026-12-02 | Strings naming several CI pigments (e.g. "iron oxides (ci 77491, ci 77492, ci 77499)") expand to one row per pigment | Claude | Applied |
| D13 | 2026-12-02 | Ownership from Wikipedia is a candidate only. It is not used in any table until checked against a primary or dated secondary source as of March 2023 | Claude | Applied (`verification_status`) |
| D14 | 2026-12-02 | Acquisition sample for the intangibles module: Coty/King Kylie (2020), e.l.f./Naturium (2023), e.l.f./rhode (2025). W3LL People (2017) not included: no PPA table in filings reviewed | Evidence | Applied |
| D15 | 2026-12-02 | The 300-string ingredient check in this phase is a Claude review, not a human check. P5 is not passed until Nahian reviews the sample | Claude | Open |

## Fragrance exclusion counts (D04)
See `outputs/audit/sample_construction.json`. Numbers are copied into the data catalogue and the working paper from that file only.

## Phase 2 additions
| # | Date | Decision | Decided by | Status |
|---|------|----------|------------|--------|
| D16 | 2026-12-02 | Ownership is verified only from primary filings dated around the snapshot (EL and Coty 10-Ks FY2022 and FY2023). TOM FORD coded as EL licence until 2023-04-27 and EL-owned from 2023-04-28, so it is a licence at the March 2023 snapshot | Evidence | Applied |
| D17 | 2026-12-02 | Unit-price sample also drops sets, minis and same-name duplicates (4,221 products) | Claude (default) | **Applied pending Nahian's objection** |
| D18 | 2026-12-02 | Ingredient engine 1.1 frozen and scored on a held-out sample; engine 1.2 fixes (bare CI numbers, CI name dictionary, period splitting, non-ingredient text) are scored on the same sample and labelled non-independent | Claude | Applied |
| D19 | 2026-12-02 | "Lip Balm & Treatment" (Makeup) and "Lip Balms & Treatments" (Skincare) kept as separate Sephora categories for now | Claude | **Needs Nahian's decision** |

## Phase 2 review and Phase 3 start (2026-12-02, Nahian's conditional approval)
| # | Date | Decision | Decided by | Status |
|---|------|----------|------------|--------|
| D07 | 2026-12-02 | Single-list rule for the primary similarity sample | Nahian | **Approved** (717 multi-list products retained in database) |
| D08 | 2026-12-02 | Fenty Beauty and Fenty Skin share founder group FG_RIHANNA; separate brand ids, products and corporate relationships kept | Nahian | **Approved**, implemented as `brands.founder_group_id` |
| D17 | 2026-12-02 | Primary unit-price sample excludes sets, minis and duplicate observations; records kept | Nahian | **Approved** |
| D19 | 2026-12-02 | Lip categories | Nahian | Conditionally approved; implemented as D19b |
| D19b | 2026-12-02 | Harmonised "Lip Balms & Treatments" = Makeup 'Lip Balm & Treatment' (76) + Skincare 'Lip Balms & Treatments' (57) = 133 products after inspecting all 147; exceptions: 10 scrubs/exfoliants kept as "Lip Scrubs & Exfoliants", 4 kits kept apart; 22 tinted balms stay in and are flagged `lip_tinted` for robustness. Lipsticks, glosses, plumpers, liners not merged. Original fields preserved | Claude under D19 | Applied |
| D20 | 2026-12-02 | Official ownership sources: L'Oréal, LVMH, Shiseido, Puig, Amorepacific, Kao, Unilever; Wikipedia not used as evidence; relationships dated to 2023-03 | Nahian | Applied |
| D21 | 2026-12-02 | Ownership taxonomy (8 types), evidence levels V1/V2, separate `operating_group` field (owner or licensee) so a group can be known while the relationship type is unresolved | Claude | Applied |
| D22 | 2026-12-02 | Duplicate observation = same brand, normalised name, parsed size and price; first record kept. Same name with different size or price = variant, kept | Claude | Applied (13 duplicates, 25 variants) |
| D23 | 2026-12-02 | Duplicate observations also removed from the similarity sample (5,052 to 5,044) | Claude | **Applied pending Nahian's objection** |
| D24 | 2026-12-02 | Unit-price sensitivity sample adds minis with one reliable metric size (4,841) | Claude under D17 | Applied |
| D25 | 2026-12-02 | SEC client reads SEC_USER_AGENT and SEC_RATE_LIMIT (default 5/s, hard cap 9/s) from a local .env; cache, exponential backoff with jitter; .env gitignored and excluded from deliverables; .env.example has placeholders only | Nahian / Claude | Applied. **No SEC requests made since: .env not yet set** |
| D26 | 2026-12-02 | Engine 1.2 frozen (SHA-256 in protocol and test). P5 results so far are development-sample results. Fresh-sample seed 20270115 pre-registered, not drawn | Nahian | Applied |
| D27 | 2026-12-02 | Acquisition shares use the 100% acquisition-date value as denominator; Coty founder contracts reported as contract-related assets, never as trademarks; preliminary Naturium lines kept as version history | Nahian | Applied |
| D28 | 2026-12-02 | Phase 3 outputs are exploratory and stored in outputs/internal with a banner | Nahian | Applied |
| D29 | 2026-12-02 | P6 not passed (39.1%). Scope-reduction proposal written (`protocol/p6_scope_reduction_proposal.md`) | Evidence | **Needs Nahian's decision** |

## Approvals of 2026-12-02 (Nahian: "go with your recommendations")
| # | Date | Decision | Decided by | Status |
|---|------|----------|------------|--------|
| D23 | 2026-12-02 | Duplicate observations removed from the similarity sample (5,044) | Nahian | **Approved** |
| D29 | 2026-12-02 | P6 scope reduction, option 1: ownership module narrowed to a verified portfolio map and the three acquisition cases; brands compared as "verified group-affiliated" vs "not verified as group-affiliated", never "independent"; assortment HHI reported only as lower/upper bounds and only in categories with operating-group coverage of at least 75% (none today, so none reported); no market-concentration or market-power claims from ownership. P6's 90% threshold is not lowered: P6 is recorded as NOT PASSED and the analyses that depended on it are dropped | Nahian | **Approved** |
| D30 | 2026-12-02 | Extra corporate websites (KOSÉ, L'Occitane, Clarins, Chanel) and CosIng deferred | Nahian | Approved (deferred) |
| D31 | 2026-12-02 | Formula families: products of the same brand with an identical canonical ingredient set (list 0) form one family; retrieval and graphs use one representative per family (lowest product_id). 5,044 products form 4,685 families; 697 products sit in multi-product families. Variants stay in the database | Nahian | **Approved**; implemented (`formula_family_id`, `is_family_representative`, `load_matrix(collapse_families=True)`) |
| D32 | 2026-12-02 | Returned P5 sheet is an AI-assisted review (every row says so). Scored for information only: 85.0% overall (Wilson 80.5-88.6), 98.2% frequency-weighted, rare strings 59.7%. Not a human check; P5 not passed. It would fail the 95% rule even if accepted | Evidence | Recorded |
| D33 | 2026-12-02 | Engine 1.2 bug: commas inside chemical locants split names ('1,2-hexanediol' -> '1' + '2-hexanediol'). Fix goes into engine 1.3, which must be scored on the untouched pre-registered sample (seed 20270115) | Claude | Pending Nahian's go-ahead |
| D33 | 2026-12-02 | Engine 1.3 approved and frozen (see p5_validation_protocol.md for hash and changes). Similarity sample 5,045 (one product now has 5+ mapped ingredients); canonical ingredients 9,234 | Nahian | **Approved**, applied |
| D34 | 2026-12-02 | Colour identity at Colour Index number level: lakes and salts sharing a CI number are one ingredient (EU convention), e.g. Red 6 and Red 7 lakes both CI 15850 | Nahian | **Approved** |
| D35 | 2026-12-02 | P5 path: (a) Nahian confirms the AI-assisted verdicts on the 1.2 sheet (all 45 non-correct rows + 30 random correct rows) as the human record for engine 1.2; (b) the formal P5 test is the fresh 1.3 sample (seed 20270115), human-labelled | Nahian | **Approved** |
| D36 | 2026-12-02 | Claude AI review of the fresh 1.3 sample (Nahian's request; her spreadsheet software unavailable). Labelled AI review everywhere; not a human check. Results: 85.0% overall (Wilson 80.5-88.6), 99.8% frequency-weighted, 0 false merges (upper bound 1.3%), frequent strings 100% (129/129), rare strings 58.0%; 82.8% on the 256 rows not seen before. P5 NOT passed: no human confirmation, and the 95% rule fails even on the AI estimate | Nahian (request) / Claude | Recorded |
| D37 | 2026-12-02 | "Buying the Brand" case studies built: three deals at 100% value basis; Coty founder contracts shown separately from trademarks; Valuation Studio (relief-from-royalty, hypothetical, labelled) with implied-royalty solver and sensitivity grid; e.l.f. presets anchored on annualised first-period sales under e.l.f. (rough anchor, caveated); no Kylie sales preset (not disclosed). rhode PPA still preliminary; later update unchecked until SEC .env is set | Claude | Built; preview published |
| D38 | 2026-12-02 | Website shell in docs/ (GitHub Pages from master /docs): cover with category unit-price ranges (shares of listings), nine-section index with honest status chips, ownership map (verified groups vs not verified), Buying the Brand live, Fine Print with P5/P6 status. Data catalogue moved to documentation/ | Claude | Built |
| D39 | 2026-12-02 | Palette amendment to D03 (Nahian: pink too bright): large fields use deep berry #7E1734; accents use #A8183F. Ivory, Ink, Lip Tint, Chrome and Capital Green unchanged | Nahian | Applied |
| D40 | 2026-12-02 | Price sample for 05 Price Architect: comparable category, one parsed metric size, not set/mini, not duplicate; ingredients not required (independent of P5); fragrance kept with its own category effects (D06); categories with 30+ products and 5+ brands. 4,546 products, 261 brands, 43 category-unit cells (P8 met) | Claude | Applied |
| D41 | 2026-12-02 | Celebrity price comparison uses a permutation test on brand price indices (9 founder groups vs random draws of other brands) as the primary result, because cluster-robust tests are unreliable with 9 treated clusters; hedonic coefficient reported alongside. Result: index 0.90x (p = 0.49); hedonic +1.5% (95% CI -16% to +22%). No premium found | Claude | Applied |

## D42 — Behind the Gloss scope (2 Dec 2026)
Built as business dossiers from Coty filings (Kylie Cosmetics, KKW Beauty/SKKN BY KIM, SKIMS). Every event tagged Filing / Company release / Reported. No TV, stock, sentiment or causal analysis. These brands are not in the Sephora snapshot, so no price or similarity claims. Open point: the FY2025 10-K text says the KKW sale was on 31 March 2025, while the Q3 10-Q and Coty's press release say 21 March; the site uses 21 March. The $142.5m derecognised amount is taken from a secondary summary of the FY2025 10-K and should be checked against the filing when SEC access is set up.

## D43 — P5 labelling by AI review plus blind human spot-check (2 Dec 2026)
Approved by Nahian. Full design and gate in `protocol/p5_validation_protocol.md`. Pass rule unchanged at 95%; engine 1.3 scores 85.0% on AI labels, so P5 is not passed. Five engine 1.2 confirmation rows (colour lakes) changed to correct under D34 by Claude at Nahian's request, recorded in the `revised_by` column of `P5_confirm_engine_1_2_FINAL.csv`.

## D44 — Full human review of the engine 1.3 fresh sample (2 Dec 2026)
Nahian chose to label all 300 rows herself, replacing D43. P5 is scored on her labels with `evaluate_p5.py`; the AI review and the 40-row spot-check sheet are kept as records only. Pass rule unchanged (95%).

## D45 — P5 labels for engine 1.3 (2 Dec 2026)
Labels are Nahian's review, described by her as human review polished with another AI tool; recorded as "Human review (AI-assisted)". D34 applied to 6 rows and error codes standardised by Claude at her request, per-row log kept. Engine 1.3 fails P5 (84.0% vs 95%).

## D46 — Engine 1.4 frozen; P5 test sample drawn (2 Dec 2026)
Engine 1.4 built from the 1.3 review errors and frozen before drawing seed 20270301 (pre-registered, see P5 protocol). Pass rule unchanged at 95%. The database is rebuilt with 1.4 (dataset 2026.12.02-e). Labels: Nahian's review, as for 1.3.

## D47 — Engine 1.4 P5 labels by AI review with a blind 40-row human spot-check (2 Dec 2026)
Chosen by Nahian (option 2). AI review gives 86.7%, below 95%; the spot-check decides whether that figure stands.

## D48 — Engine 1.4 fails P5 (2 Dec 2026)
86.7% on the AI review, confirmed by the blind spot-check (4/40 disagreements, kappa 0.80). Sections 02 and 03 stay unpublished pending Nahian's decision on the next step.

## D49 — Publish 02 and 03 as exploratory despite P5 failing (3 Dec 2026)
Nahian chose this after the 1.4 result (option 2 of three; recommended by Claude). This relaxes the Phase 2 rule "no publication until P5 passes" and is recorded as a deliberate deviation, not a pass. Conditions: every page carries an EXPLORATORY banner stating 86.7% vs 95%; claims are descriptive; dupe counts are stated as lower bounds (errors are all false splits, which hide matches); robustness on common ingredients only (where matching was 97.9% right) is shown; clusters are reported only where the pre-set ARI >= 0.8 rule holds. The blind relevance check that would choose the similarity method is still not done, so Jaccard is used as the simplest measure with TF-IDF agreement reported.

## D50 — 08 Receipts and 09 Fine Print pages (3 Dec 2026)
Receipts: a ledger of 21 headline numbers, each read from its output file by the page builder (`research/site/build_receipts_fineprint.py`), with script, source and a trust tag; sources list (TV, attention and stock-return sources omitted because those analyses were never run); rebuild commands and SHA-256 fingerprints. Fine Print: all checks with targets and results, every rule deviation (D29, D43/D45/D47, D49), what the site does not claim, data limits. The earlier homepage line "every threshold was set before results" was removed because D49 changed a rule after results were known.

## D51 — Case study report (3 Dec 2026)
LaTeX report in `research/paper/` (Times New Roman 12pt, APA 7 via biblatex-apa, every citation, table, figure and equation reference linked). Every number in the text is generated from outputs by `make_assets.py` (numbers.tex) and `make_tables.py`. Similarity sections marked exploratory; the D49 deviation and AI-assisted labelling stated in the Limitations section. PDF published at docs/gloss-margin-report.pdf.

## D52 — Checking the two flagged filing facts (5 Dec 2026)
`research/corporate_finance/check_sec_flags.py` pulls Coty 10-K/10-Q filings since April 2025 and e.l.f. filings since August 2025 through SECClient (Nahian's .env user agent, cached, rate-limited) and saves the text around every KKW/SKKN and rhode passage to `outputs/audit/sec_flag_checks.txt`. The $142.5m KKW figure and the rhode preliminary allocation stay flagged until that output is read. README rewritten to the current state of the project.

## D53 — Flagged filing facts confirmed (5 Dec 2026)
From `outputs/audit/sec_flag_checks.txt` (run by Nahian):
- Coty 10-Q for the quarter ended 31 March 2025 and 10-K FY2025/FY2026: the KKW Collaboration Agreement was terminated on 21 March 2025 and its remaining carrying amount of USD 142.5m derecognised; the 20% stake in KKW Holdings was sold on 31 March 2025; total consideration received USD 74.0m; losses of USD 71.0m (agreement) and USD 1.5m (stake). The two dates are two events, not a conflict. Secondary source (EdgarTools) removed from the site and report.
- e.l.f. 10-Q for the quarter ended 30 September 2026: rhode purchase price allocation finalised in the quarter ended 30 June 2026 with no change (goodwill 512.893, trademarks 276.3, customer relationships 104.6, total 897.527). Earnout remeasured to USD 98.5m (7.1m at acquisition, 64.7m at 31 March 2026). Status changed from preliminary to final everywhere.

## D54 — Correcting the claim that matching errors can only hide matches (5 Dec 2026)
The earlier wording ("errors can only hide a match", "counts are a lower bound", D49) was too strong and is withdrawn everywhere. Zero false merges in a 300-string sample bounds the false-merge rate only loosely (one-sided 95% upper bound about 1% of strings), and other error types raise similarity: a real ingredient dropped from one of two lists, non-ingredient text kept on both, and shared 'may contain' blocks. `research/similarity/error_direction.py` measures this. Close pairs (J >= 0.7, priced pairs) move from 45 to: 49 without 'may contain' ingredients (8 lost, 12 new), 58 without colourants (4 lost, 17 new), 42 with engine 1.4 merges undone, 20 with no canonical mapping, 61 on common ingredients only. Counts therefore move in both directions under defensible alternatives; the published counts are one estimate, not a bound.
Also corrected: (a) the denominator mix in the headline. 71 of 326,346 cross-brand same-category pairs share 70%+ of ingredients; price statistics use the 234,263 pairs with comparable unit prices, of which 45 share 70%+. (b) "Formula types/groups" renamed "ingredient-profile communities"; "shared formula" language removed. (c) The Coty paid/received comparison is no longer framed as a return or loss. (d) The celebrity estimate is described as inconclusive, not as evidence of no premium.

## D55 — Similarity relevance evaluation (5 Dec 2026)
Protocol in `research/similarity/relevance_eval.py`, fixed before labels: 30 queries (seed 20261205), five measures, pooled top-5 candidates (282 pairs), graded 0/1/2 for observable comparability. Labels so far: AI review by Claude only (not human). P@5 (grade >= 1): rank-sensitive cosine 0.82, Jaccard 0.77, weighted Jaccard 0.75, TF-IDF 0.74, composite 0.73; nDCG@5 0.83 vs 0.67 for Jaccard. Bootstrap 95% CI for rank-cosine minus Jaccard P@5: -0.02 to 0.12 (inconclusive). Caveat: the label sheet showed the first 11 disclosed ingredients, which may favour the rank-sensitive measure. Decision: Jaccard stays the primary measure; no switch on AI labels alone. A blind sheet (`relevance_eval_pairs_BLIND_for_Nahian.csv`) awaits human labels; reviewer agreement is not yet available. P5 status unchanged (not passed); 02 and 03 stay exploratory.

## D56 — Price Architect robustness specifications (5 Dec 2026)
Added after the main results were known, so they are checks, not findings (`research/econometrics/price_specs.py`). Seven versions of eq. 1: main; fragrance out; only products with highlights; 1% trimmed within cell; brands weighted equally; rating and log reviews added; unclustered HC1 errors. Anti-aging stays between +29% and +37% with every 95% CI above zero. Celebrity stays between +0.4% and +1.5% with every clustered CI spanning about −16% to +22%: inconclusive throughout. Size elasticity −0.83 to −0.98. HC1 intervals are much narrower, which shows why brand clustering is needed. A conditional price benchmark (typical-brand prediction with a 95% prediction interval from the residual SD only) is shown on the site, labelled as model output, not a fair price.

## D57 — Interactive explorers and site corrections (5 Dec 2026)
New: product neighbour explorer, threshold explorer and ingredient inspector (02); brand and product network explorers with edge-level pair evidence, ownership overlay and links per 10 products (03); ownership explorer and "Who Owns Your Makeup Bag?" (04, new page ownership.html); Price Architect lab (05, new page price-architect.html); PPA explorer with explicit denominator, amortisation schedules, cash-flow tables, reverse valuation, sensitivity choice and Founder Dependency Lab (06, all hypothetical outputs labelled); KKW figure ledger and terms (07); receipts filters and sample diagram (08); validation explorer (09). Data for the explorers is precomputed by `research/site/export_explorer_data.py`; valuation maths is tested in `tests/js/valuation.test.js`. Not built: an optional DCF in the Valuation Studio (left out; relief-from-royalty is the method the filings report).
