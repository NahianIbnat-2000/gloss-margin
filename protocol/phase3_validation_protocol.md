# Phase 3 validation protocol (similarity, retrieval, graphs)

## Publication gates
- No validated similarity findings, production nearest-neighbour rankings or definitive graph conclusions until P5 passes.
- No ownership-concentration conclusions (P6 not passed; narrowed design approved, D29).
- All Phase 3 outputs live in `outputs/internal/` with an EXPLORATORY banner.

## Methods implemented (`research/similarity/similarity.py`, `research/networks/graph.py`)
Binary Jaccard; TF-IDF cosine (smoothed IDF); position-weighted cosine (weight 1/log2(rank+1) times IDF, an experiment because label order is only informative above about 1% concentration); top-k retrieval within the harmonised category with optional same-brand exclusion; kNN graphs (union or mutual, similarity floor); Leiden communities (RB configuration, weighted) with seed-stability measured by pairwise ARI.

## Retrieval validation
Blind relevance sheet: `outputs/audit/relevance_review_sheet_BLIND.csv` (300 pairs, seed 20261203). Strata: 120 random same-category cross-brand pairs, 150 candidates proposed by the three methods (50 each, cross-brand top-5), 30 cross-category controls. Relevance (0/1/2) is judged on observable product facts only; ingredients, prices and scores are hidden; the key file is opened only after labelling. Metrics once labelled: precision@5 by method, relevance rate in random same-category pairs (base rate), and control-pair false-positive rate. Relevance is never defined by the score being evaluated.

## Required diagnostics (all run; see `outputs/internal/phase3_diagnostics.json`)
Rare-ingredient and ubiquitous-ingredient sensitivity; list-length effect; parse-uncertainty effect; simulated parse noise; category-definition sensitivity (original vs harmonised vs none); same-brand vs cross-brand; identical lists and duplicates; nearest-neighbour stability; graph threshold profile; community stability (full graph and within category).

## Decision rules proposed for after P5
- Primary method chosen on the relevance sheet (precision@5), not on internal agreement.
- Same-brand identical-list groups collapsed into one formula family before retrieval (approved, D31). After collapsing, 20 directed top-10 pairs with identical lists remain, all cross-brand; these are flagged for review, not treated as errors.
- Communities reported only where within-category mean pairwise ARI is at least 0.8 across 10 seeds.
