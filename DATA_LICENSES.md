# Data licences and terms

| Material | Where | Source | Terms |
|---|---|---|---|
| Sephora product listings (March 2023) | `data/raw/product_info.csv` | Nady Inky, *Sephora Products and Skincare Reviews*, Kaggle | CC BY 4.0. Attribution kept on every page and in the report. Line endings in the repository copy are LF, so its SHA-256 differs from the Kaggle download (CRLF); contents are the same. |
| Derived tables | `data/processed/`, `outputs/`, `docs/data/` | Built from the file above by the scripts in `pipelines/` and `research/` | CC BY 4.0, as derived from the Sephora data. |
| Company filings (Coty, e.l.f., Estée Lauder, L'Oréal, LVMH and others) | Figures in `data/reference/`, quoted evidence in `ownership_history` | SEC EDGAR and company annual reports, listed in `data/reference/sources.csv` | Public records. Short quotations are used as evidence; full documents are linked, not copied. |
| SEC response cache | `data/raw/sec_cache/` | SEC EDGAR | Not committed (`.gitignore`). |
| Press and trade reports | Links in `data/reference/kj_sources.csv` | Various publishers | Linked only; no text reproduced beyond short factual summaries. Marked "reported" on the site. |
| Code | everything under `pipelines/`, `research/`, `tests/`, `docs/assets/` | Nahian Ibnat | MIT (see `LICENSE`). |
| Report and site text | `research/paper/`, `docs/*.html` text | Nahian Ibnat | All rights reserved unless stated otherwise. |

Your SEC contact details belong in a local `.env` file, which is ignored by git. Never commit it.
