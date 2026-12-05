"""Check the two flagged filing facts against the SEC filings themselves (decision D52).

1. KKW (Coty): was USD 142.5m of KKW Collaboration Agreement value derecognised when the agreement ended in March 2025,
   and on which date was the stake sold (21 or 31 March 2025)?
2. rhode (e.l.f.): has the preliminary purchase price allocation (completed 5 August 2025) been updated in a later filing?

Run in Git Bash from the repository root, with SEC_USER_AGENT set in .env:
    python research/corporate_finance/check_sec_flags.py
Writes outputs/audit/sec_flag_checks.json and outputs/audit/sec_flag_checks.txt (text around every match), which hold
only public filing text. Requests are cached in data/raw/sec_cache/ and rate-limited by SECClient.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipelines/common"))
from sec_client import SECClient  # noqa: E402

OUT = ROOT / "outputs/audit"
COMPANIES = {
    "coty": dict(cik=1024305, forms={"10-K", "10-Q"}, since="2025-04-01",
                 patterns=[r"142\.5", r"KKW Collaboration Agreement", r"KKW Sale Agreement", r"SKKN",
                           r"March\s+(21|31),\s+2025"]),
    "elf": dict(cik=1600033, forms={"10-K", "10-Q"}, since="2025-08-01",
                patterns=[r"[Rr]hode", r"measurement period", r"purchase price allocation", r"[Gg]oodwill"]),
}
WINDOW = 450  # characters of context on each side


def text_of(raw: bytes) -> str:
    t = raw.decode("utf-8", errors="ignore")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t).replace("\xa0", " ")
    return re.sub(r"\s+", " ", t)


def filings(sec: SECClient, cik: int, forms: set, since: str) -> list[dict]:
    sub = sec.json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"]["recent"]
    rows = []
    for i, form in enumerate(sub["form"]):
        if form in forms and sub["filingDate"][i] >= since:
            rows.append(dict(form=form, filed=sub["filingDate"][i], period=sub["reportDate"][i],
                             accession=sub["accessionNumber"][i], doc=sub["primaryDocument"][i]))
    return sorted(rows, key=lambda r: r["filed"])


def scan(text: str, patterns: list[str], must_pair: str | None = None) -> list[dict]:
    hits, seen = [], set()
    for p in patterns:
        for m in re.finditer(p, text):
            a, b = max(0, m.start() - WINDOW), min(len(text), m.end() + WINDOW)
            ctx = text[a:b]
            if must_pair and not re.search(must_pair, ctx):
                continue
            key = a // 300
            if key in seen:
                continue
            seen.add(key)
            hits.append(dict(pattern=p, position=m.start(), context=ctx))
    return hits


def main():
    sec = SECClient()
    result, lines = {}, []
    for name, c in COMPANIES.items():
        result[name] = []
        # e.l.f.: keep only passages that mention rhode; Coty: only passages about KKW / SKKN
        pair = r"[Rr]hode" if name == "elf" else r"KKW|SKKN|142\.5"
        for f in filings(sec, c["cik"], c["forms"], c["since"]):
            url = SECClient.filing_url(c["cik"], f["accession"], f["doc"])
            hits = scan(text_of(sec.get(url)), c["patterns"], pair)
            result[name].append({**f, "url": url, "matches": len(hits), "hits": hits})
            lines.append(f"\n===== {name.upper()} {f['form']} filed {f['filed']} (period {f['period']}) {url}  [{len(hits)} passages]")
            for h in hits:
                lines.append(f"--- [{h['pattern']}] ...{h['context']}...")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sec_flag_checks.json").write_text(json.dumps(result, indent=1))
    (OUT / "sec_flag_checks.txt").write_text("\n".join(lines), encoding="utf-8")
    for name, fs in result.items():
        for f in fs:
            print(f"{name:5s} {f['form']:5s} filed {f['filed']}  passages: {f['matches']}")
    print("Saved outputs/audit/sec_flag_checks.json and .txt; upload the .txt to Claude.")


if __name__ == "__main__":
    main()
