"""SEC EDGAR client: declared User-Agent from local config, cache, throttle, retries with exponential backoff.

Configuration (never committed): SEC_USER_AGENT and SEC_RATE_LIMIT, read from the environment or from a local
`.env` file at the repository root (see .env.example). SEC's published fair-access limit is 10 requests per
second; the default here is 5 and the client never goes above 9. Every response is cached under
data/raw/sec_cache/ keyed by URL, so reruns make no network calls.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data/raw/sec_cache"
SEC_HARD_LIMIT = 10  # requests per second, SEC fair-access policy


def _load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def cache_path(url: str) -> Path:
    return CACHE / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".bin")


class SECClient:
    def __init__(self, offline: bool = False):
        _load_env()
        CACHE.mkdir(parents=True, exist_ok=True)
        self.offline = offline
        ua = os.environ.get("SEC_USER_AGENT", "")
        if not offline and (not ua or "YOUR_REAL_EMAIL" in ua or "@" not in ua or "example." in ua):
            raise RuntimeError("Set SEC_USER_AGENT in .env (see .env.example) with a real contact email.")
        rate = float(os.environ.get("SEC_RATE_LIMIT", "5"))
        self.ua = ua
        self.min_interval = 1.0 / min(max(rate, 0.1), SEC_HARD_LIMIT - 1)
        self._last = 0.0

    def get(self, url: str, max_tries: int = 6) -> bytes:
        p = cache_path(url)
        if p.exists():
            return p.read_bytes()
        if self.offline:
            raise FileNotFoundError(f"not cached and client is offline: {url}")
        for attempt in range(max_tries):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            req = urllib.request.Request(url, headers={"User-Agent": self.ua, "Accept-Encoding": "identity"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = r.read()
                p.write_bytes(body)
                with (CACHE / "index.jsonl").open("a") as f:
                    f.write(json.dumps({"url": url, "file": p.name, "retrieved": time.strftime("%Y-%m-%d")}) + "\n")
                return body
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504) or attempt == max_tries - 1:
                    raise
            except urllib.error.URLError:
                if attempt == max_tries - 1:
                    raise
            time.sleep(min(60, 2 ** attempt) + random.random())  # exponential backoff with jitter
        raise RuntimeError("unreachable")

    def json(self, url: str):
        return json.loads(self.get(url))

    @staticmethod
    def filing_url(cik: int, accession: str, doc: str) -> str:
        return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{doc}"
