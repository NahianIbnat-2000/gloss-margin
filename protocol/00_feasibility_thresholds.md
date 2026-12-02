# Gloss Margin: pre-registered feasibility thresholds (product-market version)

Frozen 2026-12-02, after the column profile of `product_info.csv` (names, types, missing shares, category labels)
and before computing any coverage count, similarity, price comparison or regression. Changes go in
`protocol/decision_log.md` with date and reason.

Data: Sephora product snapshot (Kaggle, nadyinky; CC BY 4.0), SHA-256
`d5ddb391be522e7bfcecbba93dd61129217c1381bf14a7580c0f6097ac8da063`.

## Definitions used by every threshold

- **Usable ingredient list**: ingredients present, exactly one disclosed list (no variant/shade headers), at least 5 parsed tokens.
- **Comparable category**: a tertiary category (secondary where tertiary is missing), excluding Value & Gift Sets, Mini Size, Tools, Brushes & Applicators, Accessories, Candles & Home Scents, High Tech Tools.
- **Comparable size**: size parses to a single mL or g quantity.
- **Celebrity-founded (primary definition)**: founded or co-founded by a person whose fame was established outside beauty (music, film, TV, modelling) before the brand's launch. Makeup-artist, influencer and hairstylist founders are classified separately. Every assignment needs a source before the protocol is frozen.

## Thresholds

| ID | Module | GO | CONDITIONAL | NO-GO |
|---|---|---|---|---|
| P1 | Kardashian-Jenner product-level analysis | >= 30 products from KKW, SKKN, Kylie Cosmetics or Kylie Skin | 10–29 | < 10: case study only |
| P2 | Dupe Economy (similarity + retrieval) | >= 10 comparable categories with >= 50 usable-list products and >= 10 brands each | 5–9 such categories | < 5 |
| P3 | Unit-price comparisons | >= 80% of the similarity sample has a comparable size | 60–79% | < 60%: listed price only |
| P4 | Celebrity conditional pricing (H2) | >= 10 celebrity brands and >= 150 celebrity products in the regression sample | 6–9 brands (wild-cluster bootstrap mandatory) | < 6 brands: drop H2 |
| P5 | Ingredient canonicalisation | Mapping precision >= 95% and parse accuracy >= 95% on a 300-string hand-checked sample | 90–94% | < 90% |
| P6 | Ownership aggregation (HHI) | Ultimate owner verified at snapshot date for brands covering >= 90% of products | 75–89% (bounds reported for the rest) | < 75% |
| P7 | Purchase price allocation cases | Per transaction: allocation table in a primary filing | Consideration disclosed, no allocation | Neither |
| P8 | Hedonic and quantile pricing (H3) | >= 3,000 products with price, comparable category and usable list | 1,500–2,999 | < 1,500 |
