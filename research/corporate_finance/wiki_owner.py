"""Ownership CANDIDATES from English Wikipedia infoboxes, fetched in batches of 50 titles (rate-limit friendly).
Output is unverified: infobox values are current-page values, not checked against March 2023."""
import json, re, sys, time, urllib.parse, urllib.request
import pandas as pd

UA = {"User-Agent": "GlossMarginResearch/0.3 (academic project; https://nahianibnat-2000.github.io/gloss-margin/)"}
API = "https://en.wikipedia.org/w/api.php?"
FIELDS = ("parent", "owner", "owners", "founder", "founders", "industry", "products")


def call(params, tries=6):
    url = API + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2})
    for k in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            time.sleep(15 * (k + 1))


def infobox(wt):
    out = {}
    for f in FIELDS:
        m = re.search(r"\|\s*" + f + r"\s*=\s*(.+)", wt)
        if m:
            v = re.sub(r"<ref.*?(</ref>|/>)", "", m.group(1))
            v = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", v)
            v = re.sub(r"\{\{(?:ubl|plainlist|unbulleted list)\|", "", v, flags=re.I)
            v = re.sub(r"\{\{[^}]*\}\}|<[^>]+>|'''?|\}\}", "", v).strip(" |")
            out[f] = v[:200]
    return out


def fetch(titles):
    res = {}
    for i in range(0, len(titles), 50):
        j = call({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1,
                  "titles": "|".join(titles[i:i + 50])})
        q = j["query"]
        back = {r["to"]: r["from"] for r in q.get("redirects", [])}
        norm = {n["to"]: n["from"] for n in q.get("normalized", [])}
        for p in q["pages"]:
            if p.get("missing") or "revisions" not in p:
                continue
            wt = p["revisions"][0]["slots"]["main"]["content"]
            asked = back.get(p["title"], p["title"]); asked = norm.get(asked, asked)
            res[asked] = (p["title"], wt)
        time.sleep(3)
    return res


def title_variants(b):
    base = re.sub(r"\s+by\s+.*$", "", b, flags=re.I).strip()
    cap = base.title() if base.isupper() or base.islower() else base
    return [cap, f"{cap} (brand)", f"{cap} (company)", f"{cap} (cosmetics)", f"{cap} Cosmetics"]


def run(brands, out):
    rows, pending = {}, list(brands)
    for k in range(5):
        want = {b: title_variants(b)[k] for b in pending}
        got = fetch(sorted(set(want.values())))
        for b, t in want.items():
            if t in got:
                title, wt = got[t]
                if re.search(r"may refer to|\{\{\s*disambig", wt[:3000], re.I):
                    continue
                if not re.search(r"cosmetic|beauty|skin|fragrance|perfume|makeup|hair|fashion|luxury", wt[:20000], re.I):
                    continue
                rows[b] = dict(brand_name=b, wiki_title=title, url="https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
                               **infobox(wt[:15000]))
        pending = [b for b in pending if b not in rows]
    for b in pending:
        rows[b] = dict(brand_name=b, wiki_title=None)
    df = pd.DataFrame([rows[b] for b in brands])
    df["verification_status"] = "candidate: Wikipedia infobox, not dated to 2023-03"
    df.to_csv(out, index=False)
    return df


if __name__ == "__main__":
    df = run(pd.read_csv(sys.argv[1]).brand_name.tolist(), sys.argv[2])
    print(df.wiki_title.notna().sum(), "of", len(df), "brands matched to an article")
