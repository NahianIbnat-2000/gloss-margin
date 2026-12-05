# Gloss Margin

**Keeping Up with the Economics of Fame.** Similar ingredients. Different prices. Why?

A research site on the economics of beauty: how alike products really are, how they are priced, who owns the brands,
and what buyers record when they buy a celebrity-linked brand. Built from 8,494 Sephora US listings (March 2023) and
company filings with the SEC.

- **Website:** https://nahianibnat-2000.github.io/gloss-margin/
- **Report (PDF, version 2.0, December 2026):** https://nahianibnat-2000.github.io/gloss-margin/gloss-margin-report.pdf (version 1 kept as `docs/gloss-margin-report-v1.pdf`)
- **Architecture and file map:** `documentation/ARCHITECTURE.md`

## Sections and status

| Section | What it shows | Status |
|---|---|---|
| 02 The Dupe Economy | Of 326,346 cross-brand pairs in the same category, 71 share 70%+ of disclosed ingredients; of the 45 with comparable unit prices, 27% differ 2× or more | Exploratory |
| 03 The Beauty Network | Brands linked by shared ingredient lists; stable ingredient-profile communities in 3 of 25 categories | Exploratory |
| 04 The Ownership Empire | Operating group known for 44.7% of listings; owner and relationship verified for 39.1% (P6 target 90%, not passed) | Narrowed scope |
| 05 The Price Architect | Brand explains 76% of within-category price variation; celebrity price difference inconclusive (9 founder groups) | Live |
| 06 Buying the Brand | Kylie Cosmetics, Naturium and rhode deal accounting; hypothetical valuation tool | Live |
| 07 Behind the Gloss | Coty and KKW Beauty: $200m paid in 2021; $74m consideration reported when the deal ended in 2025 (not a return figure) | Live |
| 08 Receipts | Every headline number traced to its script and file | Live |
| 09 The Fine Print | Checks passed and failed, rule changes, what the site does not claim | Live |

**Exploratory** means the ingredient-matching check set before the work began was not passed (86.7% of sampled names
matched correctly against a 95% target; no false merges in the 300 names checked, which does not rule them out). See `protocol/p5_validation_protocol.md` and decision D49.

All results are associations in one cross-section of list prices. Nothing here claims that ingredients, claims, fame
or ownership cause a price.

## Rebuild

One command rebuilds every number, table, figure, explorer data file and page from the raw file:

```bash
# Windows (Git Bash), macOS or Linux, from the repository root
python -m pip install -r requirements-lock.txt     # exact versions; requirements.txt has ranges
# put the raw file from Kaggle in data/raw/product_info.csv
bash scripts/rebuild.sh            # everything
bash scripts/rebuild.sh --test     # plus Python, JavaScript and browser tests
bash scripts/rebuild.sh --report   # plus the PDF (needs XeLaTeX and biber, e.g. MiKTeX or TeX Live)
```

On Windows, if `python` opens the Microsoft Store, use `py` instead: `PYTHON=py bash scripts/rebuild.sh`.
Browser tests need `python -m playwright install chromium` once. Preview the site with `cd docs && python -m http.server 8000`.
CI (`.github/workflows/ci.yml`) runs the same rebuild and all tests on every push.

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
| `research/site/` | Page builders for 02, 03, 04, 05, 08, 09 and the explorer data export |
| `scripts/` | `rebuild.sh`, the one-command rebuild |
| `tests/` | Python tests, `tests/js` valuation maths, `tests/browser` Playwright site tests |
| `docs/` | The website (GitHub Pages, `master` branch, `/docs`) |
| `data/reference/` | Hand-collected facts from filings, each with a source |
| `outputs/` | Tables, audit files and validation records |
| `protocol/` | Decision log, validation protocols, sample rules |

## Data, licence and citation

Code: MIT (`LICENSE`). Data terms: `DATA_LICENSES.md` (Sephora data CC BY 4.0, Nady Inky, Kaggle; filings are public
record). Cite with `CITATION.cff`. Every source is listed in `data/reference/sources.csv` and on the Receipts page.

## Validation status (December 2026)

- Ingredient matching (P5): 86.7% against a 95% target, not passed. 02 and 03 stay exploratory.
- Similarity measure: five measures compared on 282 pooled pairs graded by an AI model (Claude), not by a person; no
  measure clearly better, Jaccard kept (D55). A blind sheet for human grading is in `outputs/audit/`; inter-grader
  agreement is not available until it is completed.
- Ownership (P6): 39.1% verified against a 90% target, not passed.

Research by Nahian Ibnat.
