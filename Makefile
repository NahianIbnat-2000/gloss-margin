# Convenience wrapper. On Windows without make, run: bash scripts/rebuild.sh --test
.PHONY: all report test site
all:    ; bash scripts/rebuild.sh
report: ; bash scripts/rebuild.sh --report
test:   ; bash scripts/rebuild.sh --test
site:   ; cd docs && python -m http.server 8000
