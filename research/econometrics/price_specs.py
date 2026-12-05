"""05 Price Architect lab: specification explorer, diagnostics, distributions and a conditional price benchmark.

ROBUSTNESS ONLY. These specifications were added on 5 Dec 2026, after the main results (eq. 1) were known (D56).
They show how the eq. 1 associations move under other reasonable choices; they are not new findings.

Writes outputs/tables/price_specs.json and outputs/tables/price_specs_coefficients.csv.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import price_architect as PA  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/tables"
TERMS = ["lsize", *PA.CLAIMS.values(), "highlights_missing", "online_only", "sephora_exclusive", "limited_edition",
         "new", "group_verified", "celebrity"]
LABEL = {"lsize": "Log size (elasticity)", "vegan": "Vegan", "cruelty_free": "Cruelty-free", "clean_sephora": "Clean at Sephora",
         "planet_positive": "Clean + Planet Positive", "no_parabens": "Without parabens", "fragrance_free": "Fragrance free",
         "hyaluronic": "Hyaluronic acid", "vitamin_c": "Vitamin C", "anti_aging": "Anti-aging", "highlights_missing": "No highlights listed",
         "online_only": "Online only", "sephora_exclusive": "Sephora exclusive", "limited_edition": "Limited edition", "new": "New",
         "group_verified": "Owner group verified", "celebrity": "Celebrity-founded brand", "rating": "Star rating", "lreviews": "Log reviews"}
FRAG = ("Perfume", "Cologne", "Fragrance", "Rollerballs", "Body Mist", "Hair Mist", "Eau de")


def fit(d, extra=(), weights=None, cov="cluster"):
    terms = [t for t in TERMS if d[t].nunique() > 1] + list(extra)
    f = f"lp ~ C(cat_unit) + {' + '.join(terms)}"
    kw = {"cov_type": "cluster", "cov_kwds": {"groups": d.brand_id}} if cov == "cluster" else {"cov_type": "HC1"}
    m = (smf.wls(f, data=d, weights=weights) if weights is not None else smf.ols(f, data=d)).fit(**kw)
    ci = m.conf_int()
    coefs = {t: dict(b=round(float(m.params[t]), 4), se=round(float(m.bse[t]), 4), lo=round(float(ci.loc[t, 0]), 4),
                     hi=round(float(ci.loc[t, 1]), 4), p=round(float(m.pvalues[t]), 4)) for t in terms}
    return m, coefs


def main():
    d = PA.load()
    d["lreviews"] = np.log1p(d.reviews.fillna(0))
    frag = d.cat.str.contains("|".join(FRAG), case=False) | d.primary_category.eq("Fragrance")
    z = d.lp - d.groupby("cat_unit").lp.transform("mean")
    q1, q99 = z.quantile([.01, .99])
    w_brand = 1 / d.groupby("brand_id").product_id.transform("size")
    specs = [
        ("base", "Main model (eq. 1)", d, {}, "Category-unit fixed effects, brand-clustered SEs."),
        ("no_fragrance", "Fragrance left out", d[~frag], {}, "Drops fragrance categories."),
        ("with_highlights", "Only products with highlights", d[d.highlights_missing == 0], {}, "Claim tags are defined only where Sephora lists highlights."),
        ("trim", "Extreme prices trimmed", d[(z >= q1) & (z <= q99)], {}, "Drops the top and bottom 1% of price within category-unit."),
        ("brand_weighted", "Each brand weighted equally", d, {"weights": w_brand}, "Weights 1 / products per brand, so large brands do not dominate."),
        ("ratings", "Adds rating and reviews", d[d.rating.notna()], {"extra": ("rating", "lreviews")}, "Ratings and reviews may themselves respond to price; shown only as a check."),
        ("hc1", "Robust SEs, not clustered", d, {"cov": "hc1"}, "Same estimates; ignores that products of one brand are alike, so intervals are too narrow."),
    ]
    out, rows = [], []
    for key, name, data, kw, note in specs:
        data = data.reset_index(drop=True)
        if "weights" in kw:
            kw = {**kw, "weights": np.asarray(kw["weights"])}
        m, c = fit(data, **kw)
        out.append(dict(key=key, name=name, note=note, n=int(m.nobs), brands=int(data.brand_id.nunique()),
                        cells=int(data.cat_unit.nunique()), r2=round(float(m.rsquared), 3), coefs=c))
        rows += [dict(spec=key, term=t, **v) for t, v in c.items()]

    # diagnostics on the main model
    m, _ = fit(d)
    res = m.resid
    hist, edges = np.histogram(res, bins=40)
    qs = np.linspace(.01, .99, 33)
    from scipy.stats import norm
    sd = float(res.std(ddof=int(m.df_model) + 1))
    X = m.model.exog
    names = m.model.exog_names
    vif = {}
    for t in TERMS:
        if t in names:
            j = names.index(t)
            others = np.delete(X, j, axis=1)
            beta, *_ = np.linalg.lstsq(others, X[:, j], rcond=None)
            r2 = 1 - ((X[:, j] - others @ beta) ** 2).sum() / ((X[:, j] - X[:, j].mean()) ** 2).sum()
            vif[t] = round(float(1 / max(1 - r2, 1e-9)), 2)
    by_brand = pd.Series(res.values, index=d.brand_id).groupby(level=0).mean()
    diag = dict(resid_sd=round(sd, 4), resid_hist=dict(counts=hist.tolist(), edges=[round(float(e), 3) for e in edges]),
                qq=[[round(float(norm.ppf(q) * sd), 3), round(float(np.quantile(res, q)), 3)] for q in qs],
                vif=vif, share_resid_variance_between_brands=round(float((by_brand.reindex(d.brand_id).values ** 2).sum() / (res ** 2).sum()), 3),
                skew=round(float(pd.Series(res).skew()), 3), kurtosis=round(float(pd.Series(res).kurt()), 3))

    # distributions: log unit price by category-unit (largest 16)
    dist = []
    for c, g in d.groupby("cat_unit"):
        p = g.unit_price_per_100
        dist.append(dict(cell=c, n=len(g), brands=int(g.brand_id.nunique()),
                         q=[round(float(x), 2) for x in p.quantile([.05, .25, .5, .75, .95])]))
    dist = sorted(dist, key=lambda x: -x["n"])

    # benchmark: typical-brand prediction with a 95% prediction interval (residual SD only; parameter uncertainty ignored)
    fe = {"base": float(m.params["Intercept"])}
    for k, v in m.params.items():
        if k.startswith("C(cat_unit)"):
            fe[k.split("[T.")[1].rstrip("]")] = float(v)
    base_cell = sorted(d.cat_unit.unique())[0]
    cells = {c: round(fe["base"] + fe.get(c, 0.0), 4) for c in sorted(d.cat_unit.unique())}
    sizes = d.groupby("cat_unit").size_qty.quantile([.1, .5, .9]).unstack().round(2)
    bench = dict(cells={c: dict(a=a, unit=c.split(" | ")[1], size=sizes.loc[c].tolist(), n=int((d.cat_unit == c).sum())) for c, a in cells.items()},
                 b={t: round(float(m.params[t]), 4) for t in TERMS if t in m.params}, sd=round(sd, 4), base_cell=base_cell,
                 note="Covariates other than size and claim tags held at zero (not online-only, not exclusive, etc.); group_verified and celebrity at 0.")
    res_json = dict(status="robustness, added after main results (D56)", labels=LABEL, specs=out, diagnostics=diag,
                    distributions=dist, benchmark=bench)
    (OUT / "price_specs.json").write_text(json.dumps(res_json, separators=(",", ":")))
    pd.DataFrame(rows).to_csv(OUT / "price_specs_coefficients.csv", index=False)
    for s in out:
        c = s["coefs"]
        print(f"{s['key']:16s} n={s['n']:5d} r2={s['r2']} size={c['lsize']['b']:+.3f} anti={c['anti_aging']['b']:+.3f} "
              f"[{c['anti_aging']['lo']:+.3f},{c['anti_aging']['hi']:+.3f}] celeb={c['celebrity']['b']:+.3f} [{c['celebrity']['lo']:+.3f},{c['celebrity']['hi']:+.3f}]")
    print(diag["vif"], diag["share_resid_variance_between_brands"], diag["skew"], diag["kurtosis"])


if __name__ == "__main__":
    main()
