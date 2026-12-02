# Gloss Margin — research repository (Phase 2)

Similar ingredients. Different prices. Why?

## Rebuild (Windows Git Bash)
```bash
python -m pip install pandas duckdb pyarrow pytest
python pipelines/build_db.py
python -m pytest tests
```
Raw data: `data/raw/product_info.csv` (Sephora Products dataset, Nady Inky, CC BY 4.0). Reference tables in `data/reference/` come from SEC filings listed in `sources.csv`.

Key documents: `protocol/decision_log.md`, `protocol/sample_construction.md`, `protocol/00_feasibility_thresholds.md`, `documentation/data_catalogue.md`, `outputs/audit/`.

## Website
The public site lives in `docs/` (GitHub Pages: branch `master`, folder `/docs`): https://nahianibnat-2000.github.io/gloss-margin/
