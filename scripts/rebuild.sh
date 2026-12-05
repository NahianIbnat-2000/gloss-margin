#!/usr/bin/env bash
# One-command rebuild of every number, table, figure, explorer data file and page.
# Works in Git Bash on Windows, macOS and Linux. Run from the repository root:  bash scripts/rebuild.sh
# Options: --report also compiles the LaTeX report (needs XeLaTeX + biber); --test also runs the tests.
set -euo pipefail
PY=${PYTHON:-python}
command -v "$PY" >/dev/null 2>&1 || PY=python3
step(){ echo; echo "== $*"; }
[ -f data/raw/product_info.csv ] || { echo "Missing data/raw/product_info.csv (download from Kaggle; see README)"; exit 1; }
step "Database";               $PY pipelines/build_db.py
step "02 Dupe Economy";        $PY research/similarity/dupe_economy.py
step "02 Cleaning-error test"; $PY research/similarity/error_direction.py
step "02 Relevance scores";    $PY research/similarity/relevance_eval.py score
step "03 Beauty Network";      $PY research/networks/beauty_network.py
step "05 Price Architect";     $PY research/econometrics/price_architect.py
step "05 Specifications";      $PY research/econometrics/price_specs.py
step "Explorer data";          $PY research/site/export_explorer_data.py
step "Site pages";             $PY research/site/build_dupe_network_pages.py
$PY research/site/build_receipts_fineprint.py
$PY research/site/build_price_architect.py
$PY research/site/build_ownership.py
cp frontend/buying-the-brand/index.html docs/buying-the-brand.html
step "Report assets";          $PY research/paper/make_assets.py; $PY research/paper/make_tables.py
for a in "$@"; do
  case "$a" in
    --report) step "Report"; (cd research/paper && latexmk -xelatex -interaction=nonstopmode -halt-on-error gloss_margin_report.tex) && cp research/paper/gloss_margin_report.pdf docs/gloss-margin-report.pdf ;;
    --test) step "Tests"; $PY -m pytest -q tests --ignore=tests/browser; node --test tests/js/valuation.test.js
            if $PY -c "import playwright" 2>/dev/null; then $PY -m pytest -q tests/browser; else echo "playwright not installed: browser tests skipped"; fi ;;
  esac
done
echo; echo "Done."
