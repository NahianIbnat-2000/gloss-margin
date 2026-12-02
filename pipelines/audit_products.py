"""Phase 1 product audit for Gloss Margin. Reads the raw Sephora file; writes outputs/audit/*.csv and a JSON summary."""
import ast
import json
import re
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore", category=SyntaxWarning)
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/product_info.csv"
OUT = ROOT / "outputs/audit"; OUT.mkdir(parents=True, exist_ok=True)

EXCLUDE = {"Value & Gift Sets", "Mini Size", "Tools", "Brushes & Applicators", "Accessories",
           "Candles & Home Scents", "High Tech Tools", "Beauty Tools", "Hair Tools", "Beauty Accessories"}
KJ = ["kylie cosmetics", "kylie skin", "kkw", "skkn"]
CELEB_PRIMARY = {  # provisional; each needs a source before freeze
    "Fenty Beauty by Rihanna": "Rihanna", "Fenty Skin": "Rihanna", "Rare Beauty by Selena Gomez": "Selena Gomez",
    "HAUS LABS BY LADY GAGA": "Lady Gaga", "PATTERN by Tracee Ellis Ross": "Tracee Ellis Ross",
    "GXVE BY GWEN STEFANI": "Gwen Stefani", "ROSE INC": "Rosie Huntington-Whiteley", "KORA Organics": "Miranda Kerr",
    "JLo Beauty": "Jennifer Lopez", "goop": "Gwyneth Paltrow",
}
OTHER_PERSONA = {  # alternative-definition candidates, not in the primary set
    "HUDA BEAUTY": "influencer / makeup artist", "ONE/SIZE by Patrick Starrr": "influencer / makeup artist",
    "JVN": "TV personality / hairstylist", "Gisou": "influencer", "MAKEUP BY MARIO": "makeup artist",
    "PAT McGRATH LABS": "makeup artist", "Westman Atelier": "makeup artist", "PATRICK TA": "makeup artist",
    "Danessa Myricks Beauty": "makeup artist", "Charlotte Tilbury": "makeup artist", "Bobbi Brown": "makeup artist",
    "Laura Mercier": "makeup artist", "OUAI": "hairstylist",
}


def split_top(s: str):
    """Split on commas that are not inside parentheses or brackets."""
    out, depth, cur = [], 0, []
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def norm_token(t: str) -> str:
    t = t.strip().strip(".").strip("*").strip()
    t = re.sub(r"\s+", " ", t).lower()
    return t


def parse_ingredients(raw):
    if not isinstance(raw, str):
        return dict(status="missing", n_lists=0, tokens=[])
    try:
        parts = ast.literal_eval(raw)
    except Exception:
        return dict(status="unparseable", n_lists=0, tokens=[])
    headers = [p for p in parts if p.strip().endswith(":") and len(p) < 90]
    bullets = [p for p in parts if p.strip().startswith("-")]
    body = " ".join(p for p in parts if p not in headers and p not in bullets)
    toks = [norm_token(t) for t in split_top(body)]
    toks = [t for t in toks if 1 < len(t) < 120]
    status = "multi_list" if len(headers) >= 2 else ("too_short" if len(toks) < 5 else "usable")
    return dict(status=status, n_lists=max(1, len(headers)), tokens=toks, n_bullets=len(bullets))


SIZE_RE = re.compile(r"(\d*\.?\d+)\s*(fl\.?\s*oz|oz|ml|g|kg|l)\b", re.I)


def parse_size(s):
    if not isinstance(s, str):
        return (None, None, "missing")
    hits = SIZE_RE.findall(s)
    metric = [(float(v), u.lower()) for v, u in hits if u.lower() in ("ml", "g", "kg", "l")]
    units = {u for _, u in metric}
    if len(metric) == 1 or (len(units) == 1 and len({v for v, _ in metric}) == 1):
        v, u = metric[0]
        return ({"kg": v * 1000, "l": v * 1000}.get(u, v), "g" if u in ("g", "kg") else "ml", "parsed")
    if len(metric) > 1:
        return (None, None, "multiple_quantities")
    return (None, None, "no_metric_unit")


def run():
    d = pd.read_csv(RAW)
    p = d.ingredients.map(parse_ingredients)
    d["ing_status"] = p.map(lambda x: x["status"]); d["n_tokens"] = p.map(lambda x: len(x["tokens"]))
    d["n_lists"] = p.map(lambda x: x["n_lists"])
    sz = d["size"].map(parse_size)
    d["size_qty"] = sz.map(lambda x: x[0]); d["size_unit"] = sz.map(lambda x: x[1]); d["size_status"] = sz.map(lambda x: x[2])
    d["cat"] = d.tertiary_category.fillna(d.secondary_category)
    d["comparable_cat"] = ~d.secondary_category.isin(EXCLUDE) & ~d.cat.isin(EXCLUDE) & ~d.primary_category.isin(["Mini Size", "Gifts", "Tools & Brushes"])
    d["celeb"] = d.brand_name.isin(CELEB_PRIMARY)
    d["kj"] = d.brand_name.str.lower().str.contains("|".join(KJ))
    d["name_key"] = d.brand_name.str.lower() + "|" + d.product_name.str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.strip()
    d["dup_name"] = d.duplicated("name_key", keep=False)
    d["set_or_mini"] = d.secondary_category.isin(["Value & Gift Sets", "Mini Size"]) | (d.primary_category == "Mini Size") \
        | d.product_name.str.contains(r"\b(?:mini|set|kit|duo|trio)\b", case=False, regex=True)
    usable = (d.ing_status == "usable") & d.comparable_cat

    # all ingredient tokens (usable lists only) for vocabulary size
    vocab = pd.Series([t for x, u in zip(p, usable) if u for t in x["tokens"]])

    s = dict(
        raw_rows=int(len(d)), unique_product_ids=int(d.product_id.nunique()), brands=int(d.brand_name.nunique()),
        primary_categories=int(d.primary_category.nunique()), tertiary_or_secondary_categories=int(d.cat.nunique()),
        price_complete=float(d.price_usd.notna().mean()), sale_price_present=float(d.sale_price_usd.notna().mean()),
        ingredients_present=float(d.ingredients.notna().mean()),
        ing_status=d.ing_status.value_counts().to_dict(),
        size_status=d.size_status.value_counts().to_dict(),
        duplicate_name_rows=int(d.dup_name.sum()), duplicate_name_groups=int(d[d.dup_name].name_key.nunique()),
        sets_or_minis=int(d.set_or_mini.sum()), comparable_category_rows=int(d.comparable_cat.sum()),
        analytic_sample_usable_list=int(usable.sum()),
        analytic_sample_usable_list_and_size=int((usable & (d.size_status == "parsed")).sum()),
        analytic_sample_excl_sets_minis_dups=int((usable & ~d.set_or_mini & ~d.dup_name).sum()),
        distinct_ingredient_strings_usable=int(vocab.nunique()), mean_tokens_usable=float(d.loc[usable, "n_tokens"].mean()),
        kardashian_jenner_products=int(d.kj.sum()),
        celeb_brands_present=sorted(d.loc[d.celeb, "brand_name"].unique().tolist()),
        celeb_products=int(d.celeb.sum()), celeb_products_usable=int((d.celeb & usable).sum()),
        celeb_brands_usable=int(d.loc[d.celeb & usable, "brand_name"].nunique()),
        absent_candidates=[b for b in ["Kylie Cosmetics", "Kylie Skin", "KKW Beauty", "SKKN by Kim", "Rhode", "Florence by Mills",
                                       "e.l.f.", "NYX", "Maybelline"] if not d.brand_name.str.lower().str.contains(b.lower().split()[0].replace(".", r"\.")).any()],
    )
    # category coverage matrix
    g = d[usable].groupby(["primary_category", "cat"])
    cm = pd.DataFrame({
        "usable_products": g.size(), "brands": g.brand_name.nunique(),
        "celeb_products": g.celeb.sum(), "celeb_brands": g.apply(lambda x: x.loc[x.celeb, "brand_name"].nunique()),
        "size_parsed_share": g.apply(lambda x: (x.size_status == "parsed").mean()).round(3),
        "median_price_usd": g.price_usd.median(),
    }).reset_index().sort_values("usable_products", ascending=False)
    cm.to_csv(OUT / "category_coverage.csv", index=False)
    qual = cm[(cm.usable_products >= 50) & (cm.brands >= 10)]
    s["P2_qualifying_categories"] = int(len(qual))
    s["P3_size_share_in_qualifying"] = float(d[usable & d.cat.isin(qual.cat)].size_status.eq("parsed").mean()) if len(qual) else 0.0
    s["P8_hedonic_sample"] = int(usable.sum())
    # brand coverage (persona classes)
    br = d.groupby("brand_name").agg(products=("product_id", "size"), usable=("ing_status", lambda x: int((x == "usable").sum())),
                                     median_price=("price_usd", "median")).reset_index()
    br["persona_class"] = br.brand_name.map(lambda b: "celebrity (primary)" if b in CELEB_PRIMARY else OTHER_PERSONA.get(b, ""))
    br["person"] = br.brand_name.map(CELEB_PRIMARY)
    br.sort_values("products", ascending=False).to_csv(OUT / "brand_coverage.csv", index=False)
    # status decisions (mechanical)
    def lvl(v, go, cond):
        return "GO" if v >= go else ("CONDITIONAL" if v >= cond else "NO-GO")
    s["status"] = {
        "P1_kardashian_products": lvl(s["kardashian_jenner_products"], 30, 10),
        "P2_dupe_economy": lvl(s["P2_qualifying_categories"], 10, 5),
        "P3_unit_price": lvl(s["P3_size_share_in_qualifying"], 0.8, 0.6),
        "P4_celebrity_pricing": "GO" if s["celeb_brands_usable"] >= 10 and s["celeb_products_usable"] >= 150 else
                                ("CONDITIONAL" if s["celeb_brands_usable"] >= 6 else "NO-GO"),
        "P8_hedonic": lvl(s["P8_hedonic_sample"], 3000, 1500),
        "P5_canonicalisation": "PENDING (needs 300-string hand check)",
        "P6_ownership": "PENDING (ownership registry not built)",
    }
    # samples for manual review
    d.loc[d.ing_status == "multi_list", ["product_id", "brand_name", "product_name", "n_lists"]].head(50).to_csv(OUT / "sample_multi_list.csv", index=False)
    d.loc[d.size_status != "parsed", ["product_id", "brand_name", "product_name", "size", "size_status"]].sample(60, random_state=1).to_csv(OUT / "sample_unparsed_size.csv", index=False)
    vocab.value_counts().head(200).rename_axis("token").reset_index(name="products").to_csv(OUT / "top_ingredient_tokens.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(s, indent=2, default=str))
    return s, cm, br


if __name__ == "__main__":
    s, cm, br = run()
    print(json.dumps(s, indent=1, default=str))
    print(cm.head(30).to_string(index=False))
