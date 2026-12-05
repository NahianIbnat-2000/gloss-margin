# Gloss Margin

**Keeping Up with the Economics of Fame.** Similar ingredients. Different prices. Why?

A research site on the economics of beauty: how alike products really are, how they are priced, who owns the brands,
and what buyers record when they buy a celebrity-linked brand. Built from 8,494 Sephora US listings (March 2023) and
company filings with the SEC.

- **Website:** https://nahianibnat-2000.github.io/gloss-margin/
- **Report (PDF, December 2026):** https://nahianibnat-2000.github.io/gloss-margin/gloss-margin-report.pdf

## Sections and status

| Section | What it shows | Status |
|---|---|---|
| 02 The Dupe Economy | Of 326,346 cross-brand pairs in the same category, 45 share 70%+ of ingredients; 27% of those still differ 2× or more in unit price | Exploratory |
| 03 The Beauty Network | Brands linked by shared ingredient lists; stable formula groups in 3 of 25 categories | Exploratory |
| 04 The Ownership Empire | Listings by verified owner (10 groups, 44.7% of listings) | Narrowed scope |
| 05 The Price Architect | Brand explains 76% of within-category price variation; no uniform celebrity premium | Live |
| 06 Buying the Brand | Kylie Cosmetics, Naturium and rhode deal accounting; hypothetical valuation tool | Live |
| 07 Behind the Gloss | Coty and KKW Beauty: $200m paid in 2021, $74m received on exit in 2025 | Live |
| 08 Receipts | Every headline number traced to its script and file | Live |
| 09 The Fine Print | Checks passed and failed, rule changes, what the site does not claim | Live |

**Exploratory** means the ingredient-matching check set before the work began was not passed (86.7% of sampled names
matched correctly against a 95% target; no false merges). See `protocol/p5_validation_protocol.md` and decision D49.

All results are associations in one cross-section of list prices. Nothing here claims that ingredients, claims, fame
or ownership cause a price.

## Rebuild (Windows, Git Bash)

```bash
python -m pip install -r requirements.txt
# put the raw file from Kaggle in data/raw/product_info.csv
python pipelines/build_db.py
python research/similarity/dupe_economy.py
python research/networks/beauty_network.py
python research/econometrics/price_architect.py
python -m pytest -q
```

Report (needs a TeX installation with `xelatex` and `biber`, for example MiKTeX):

```bash
cd research/paper
python make_assets.py && python make_tables.py
xelatex -interaction=nonstopmode gloss_margin_report.tex && biber gloss_margin_report && xelatex -interaction=nonstopmode gloss_margin_report.tex && xelatex -interaction=nonstopmode gloss_margin_report.tex
```

SEC requests (`pipelines/common/sec_client.py`) need a contact email in `.env`; copy `.env.example` and fill it in.
`.env` is never committed.

## Repository map

| Folder | Contents |
|---|---|
| `pipelines/` | Database build (DuckDB + Parquet) and the SEC client |
| `research/ingredients/` | Ingredient-matching engine (1.4, frozen) and its review tools |
| `research/similarity/`, `research/networks/` | 02 and 03 analyses |
| `research/econometrics/` | 05 price model |
| `research/corporate_finance/`, `research/valuation/`, `research/case_studies/` | 04, 06, 07 |
| `research/paper/` | LaTeX report, figure and table scripts |
| `research/site/` | Page builders for 02, 03, 08, 09 |
| `docs/` | The website (GitHub Pages, `master` branch, `/docs`) |
| `data/reference/` | Hand-collected facts from filings, each with a source |
| `outputs/` | Tables, audit files and validation records |
| `protocol/` | Decision log, validation protocols, sample rules |

## Data and licence

Sephora data: *Sephora Products and Skincare Reviews*, Nady Inky, Kaggle, CC BY 4.0. Company filings are public record.
Every source is listed in `data/reference/sources.csv` and on the Receipts page.

Research by Nahian Ibnat.
