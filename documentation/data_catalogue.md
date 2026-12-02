# Data catalogue — gloss_margin.duckdb (version 2026.12.02-b)

Build: `python pipelines/build_db.py`. Tests: `python -m pytest tests`. SEC downloads: `pipelines/common/sec_client.py` (needs a local `.env`; see `.env.example`).

| Table | Rows | Grain | Key fields | Source |
|---|---|---|---|---|
| products | 8,494 | product | ids, original categories, `harmonised_category`, `harmonisation_rule`, `lip_tinted`, size, sample flags, `duplicate_observation`, `size_or_price_variant` | SRC_SEPHORA |
| product_prices | 8,494 | product x snapshot | listed, promotional, value price; unit price per 100 mL/g | SRC_SEPHORA |
| ingredients | 9,455 | canonical ingredient | canonical_name, CI reference, common_name | engine 1.2 (frozen) |
| ingredient_variants | 12,256 | raw string -> canonical | method, confidence, review status | engine 1.2 |
| product_ingredients | 260,884 | product x list x position | disclosed_order, optional, parsing_confidence | engine 1.2 |
| brands | 304 | brand | founder_classification, founder_name, `founder_group_id` | protocol definition |
| ownership_history | 305 | brand x relationship x period | relationship_type (8 fixed types), ultimate_parent, operating_group, stake, dates, evidence_level, evidence_quote, source_id, valid_at_snapshot | official sources |
| transactions | 3 | acquisition | consideration, NCI, contingent consideration | SEC filings |
| transactions_accounting_summary | 3 | acquisition | dates, interest, basis, denominator, goodwill/contract/trademark/customer shares, useful lives, status | derived from PPA |
| purchase_price_allocations | 36 | transaction x line | amount, class, life, method, `ppa_version` | SEC filings |
| ppa_version_history | 4 | superseded lines | preliminary figures later revised | SEC filings |
| sources | 23 | source | url, publisher, dates | — |
| research_outputs | 1 | build | versions | — |

## Rules carried by the data
- Fragrance excluded only through `in_similarity_sample` (and flags built on it). Present in every table.
- Ownership: exactly one row per brand is `valid_at_snapshot`; unresolved brands are explicit rows, never coded independent; TOM FORD is a licence at the snapshot; Dr. Dennis Gross is unresolved at the snapshot (Shiseido deal closed 2024).
- Assortment concentration uses product-listing shares and is never market concentration.

## Internal (exploratory) outputs
`outputs/internal/`: nearest-neighbour tables for three methods, diagnostics JSON, graph threshold profile. Not for publication until P5 passes.
