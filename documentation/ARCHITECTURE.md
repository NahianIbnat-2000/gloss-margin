# Architecture

```mermaid
flowchart LR
  subgraph raw[data/raw]
    A[product_info.csv<br/>Sephora, Kaggle CC BY 4.0]
  end
  subgraph ref[data/reference]
    R1[sources.csv, transactions.csv,<br/>purchase_price_allocations.csv,<br/>ownership evidence]
  end
  A --> B[pipelines/build_db.py<br/>ingredient engine 1.4]
  R1 --> B
  B --> C[(data/processed<br/>gloss_margin.duckdb + parquet)]
  C --> S1[research/similarity<br/>dupe_economy, error_direction,<br/>relevance_eval]
  C --> S2[research/networks<br/>beauty_network]
  C --> S3[research/econometrics<br/>price_architect, price_specs]
  C --> S4[research/corporate_finance<br/>acquisitions]
  S1 & S2 & S3 & S4 --> O[(outputs/tables, outputs/audit)]
  O --> W[research/site builders<br/>+ export_explorer_data]
  W --> D[docs/ : GitHub Pages site<br/>pages + docs/data JSON + docs/assets JS]
  O --> P[research/paper<br/>make_assets, make_tables]
  P --> PDF[gloss_margin_report.pdf]
  PDF --> D
```

| Layer | Folder | What is in it | Edited by hand? |
|---|---|---|---|
| Raw | `data/raw/` | The Sephora CSV exactly as downloaded (plus an ignored SEC cache) | Never |
| Reference | `data/reference/` | Facts typed from filings, each row with a source id | Yes, with a source |
| Processed | `data/processed/` | Database and parquet tables built by `pipelines/build_db.py` | Never |
| Outputs | `outputs/tables`, `outputs/audit` | Every number used on the site and in the report | Never (label sheets in `outputs/audit` are filled in by reviewers) |
| Site | `docs/` | HTML pages, `docs/data/*.json` for the explorers, `docs/assets/*.js` | Pages for 01, 07 by hand; others generated |
| Report | `research/paper/` | LaTeX source, `numbers.tex` (generated), figures (generated) | `.tex` and `.bib` by hand |
| Rules | `protocol/` | Pre-set checks and the decision log (D01 to D57) | Yes |

Rebuild everything: `bash scripts/rebuild.sh` (add `--test` to run all tests, `--report` to compile the PDF).
