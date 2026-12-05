"""Figures (PDF) and in-text numbers (numbers.tex) for the Gloss Margin report. Every value is read from outputs."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
T, A, OUT = ROOT / "outputs/tables", ROOT / "outputs/audit", ROOT / "research/paper/figures"
OUT.mkdir(parents=True, exist_ok=True)
BERRY, PINK, INK, GREY, LIGHT = "#7E1734", "#A8183F", "#171717", "#8C8C8C", "#D9D4CF"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GREY, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.grid": True, "grid.color": "#EEEEEE", "grid.linewidth": .8, "axes.axisbelow": True})


def j(p):
    return json.load(open(p))


def fig_bins(de):
    b = pd.DataFrame(de["bins"])
    lab = [f"{int(round(float(x.strip('[)').split(',')[0]) * 100))}–{min(100, int(round(float(x.strip('[)').split(',')[1]) * 100)))}" for x in b.bin]
    fig, ax = plt.subplots(figsize=(6.3, 3.1))
    x = np.arange(len(b))
    ax.bar(x, b.median_ratio - 1, bottom=1, width=.55, color=PINK, label="Median price gap")
    ax.vlines(x, b.p25, b.p75, color=INK, lw=1.6, label="Interquartile range")
    ax.set_xticks(x, lab, fontsize=8.5)
    ax.set_xlabel("Share of ingredients the two products have in common (Jaccard, %)")
    ax.set_ylabel("Unit-price ratio (higher / lower)")
    ax.set_ylim(1, 3.4)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout(); fig.savefig(OUT / "fig_price_gap_by_overlap.pdf"); plt.close(fig)


def fig_forest(pa):
    names = {"vegan": "Vegan", "cruelty_free": "Cruelty-free", "clean_sephora": "Clean at Sephora", "planet_positive": "Planet positive",
             "no_parabens": "Without parabens", "fragrance_free": "Fragrance free", "hyaluronic": "Hyaluronic acid",
             "vitamin_c": "Vitamin C", "anti_aging": "Anti-aging", "highlights_missing": "No claims listed",
             "online_only": "Online only", "sephora_exclusive": "Sephora exclusive", "limited_edition": "Limited edition",
             "new": "New", "group_verified": "Verified group owner", "celebrity": "Celebrity founder"}
    c = [r for r in pa["hedonic"]["coefficients"] if r["term"] != "lsize"]
    c = sorted(c, key=lambda r: r["pct_diff"])
    fig, ax = plt.subplots(figsize=(6.3, 4.0))
    for i, r in enumerate(c):
        lo, hi = r["pct_ci"]
        sig = lo > 0 or hi < 0
        ax.hlines(i, lo, hi, color=INK if sig else GREY, lw=1.6)
        ax.plot(r["pct_diff"], i, "o", color=PINK if sig else "white", mec=INK if sig else GREY, ms=5.5)
    ax.axvline(0, color=INK, lw=.8)
    ax.set_yticks(range(len(c)), [names[r["term"]] for r in c], fontsize=8.8)
    ax.set_xlabel("Difference in unit price, % (95% confidence interval, clustered by brand)")
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(OUT / "fig_hedonic_forest.pdf"); plt.close(fig)


def fig_ppa(tx):
    rows = [("Kylie Cosmetics (Coty, 2020)", "T_COTY_KYLIE"), ("Naturium (e.l.f., 2023)", "T_ELF_NATURIUM"), ("rhode (e.l.f., 2025)", "T_ELF_RHODE")]
    parts = [("goodwill_share", "Goodwill", INK), ("contract_related_share", "Founder contracts", BERRY), ("trademark_share", "Trademarks", PINK),
             ("customer_share", "Customer relationships", "#E58FA8"), (None, "Other net assets", LIGHT)]
    fig, ax = plt.subplots(figsize=(6.3, 2.4))
    for i, (lab, k) in enumerate(rows):
        left = 0
        for col, name, colr in parts:
            v = 1 - sum(tx.loc[k, c] for c, _, _ in parts if c) if col is None else tx.loc[k, col]
            ax.barh(i, v, left=left, color=colr, edgecolor="white", lw=1.5, label=name if i == 0 else None)
            if v >= .07:
                ax.text(left + v / 2, i, f"{v * 100:.0f}%", ha="center", va="center", fontsize=8, color="white" if colr in (INK, BERRY, PINK) else INK)
            left += v
    ax.set_yticks(range(3), [r[0] for r in rows], fontsize=8.8); ax.invert_yaxis()
    ax.set_xlim(0, 1); ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Share of 100% acquisition-date value"); ax.grid(False)
    ax.legend(ncol=5, frameon=False, fontsize=7.6, loc="upper center", bbox_to_anchor=(.42, -.32), handlelength=1)
    fig.tight_layout(); fig.savefig(OUT / "fig_ppa_composition.pdf"); plt.close(fig)


def fig_ari(bn):
    s = sorted(bn["stability"], key=lambda r: r["mean_pairwise_ARI"])
    fig, ax = plt.subplots(figsize=(6.3, 4.6))
    for i, r in enumerate(s):
        ok = r["reported"]
        ax.hlines(i, .4, r["mean_pairwise_ARI"], color=LIGHT, lw=1.2)
        ax.plot(r["mean_pairwise_ARI"], i, "o", color=PINK if ok else "white", mec=INK if ok else GREY, ms=5.5)
    ax.axvline(.8, color=INK, ls="--", lw=.9); ax.text(.802, len(s) - .6, "0.8 rule", fontsize=8)
    ax.set_yticks(range(len(s)), [f"{r['category']} ({r['nodes']})" for r in s], fontsize=8)
    ax.set_xlim(.4, 1); ax.set_xlabel("Mean pairwise adjusted Rand index across 10 Leiden runs"); ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(OUT / "fig_cluster_stability.pdf"); plt.close(fig)


def main():
    de, bn, pa = j(T / "dupe_economy.json"), j(T / "beauty_network.json"), j(T / "price_architect.json")
    tx = pd.read_csv(ROOT / "data/reference/transactions_accounting_summary.csv").set_index("transaction_id")
    fig_bins(de); fig_forest(pa); fig_ppa(tx); fig_ari(bn)
    print("figures ok")


if __name__ == "__main__":
    main()


def numbers():
    de, bn, pa = j(T / "dupe_economy.json"), j(T / "beauty_network.json"), j(T / "price_architect.json")
    sc, oc = j(A / "sample_construction.json"), j(A / "ownership_coverage.json")
    p13, sp = j(A / "P5_results_engine_1_3_HUMAN_REVIEW.json"), j(A / "P5_spot_check_engine_1_4_result.json")
    import sys
    sys.path.insert(0, str(ROOT / "research/ingredients"))
    from evaluate_p5 import score
    p14 = score(pd.read_csv(A / "P5_fresh_sample_engine_1_4_AI_REVIEW_by_Claude.csv"))
    m, rc = de["main"], de["robust_common_ingredients_only"]
    ed, rel, ps = j(T / "error_direction.json"), j(T / "relevance_eval_results_AI.json"), j(T / "price_specs.json")
    cl = [v["jaccard>=0.7"]["pairs"] for v in ed.values() if isinstance(v, dict) and "jaccard>=0.7" in v]
    sp_anti = [(np.exp(x["coefs"]["anti_aging"]["b"]) - 1) * 100 for x in ps["specs"]]
    sp_cel = [(np.exp(x["coefs"]["celebrity"]["b"]) - 1) * 100 for x in ps["specs"]]
    coef = {c["term"]: c for c in pa["hedonic"]["coefficients"]}
    pct = lambda x, d=1: f"{round(x * 100 + 1e-9, d):.{d}f}"
    N = dict(
        RawProducts=f"{sc['raw_products']:,}", FragranceRaw=f"{sc['fragrance_products_raw']:,}", FragranceRemoved=f"{sc['fragrance_removed_from_similarity']:,}",
        SimSample=f"{sc['similarity_sample']:,}", Families=f"{sc['formula_families_in_similarity_sample']:,}", UnitSample=f"{sc['unit_price_sample']:,}",
        MultiList=f"{sc['multi_list_products_excluded_from_primary']:,}", RawStrings=f"{sc['distinct_raw_ingredient_strings']:,}", Canonical=f"{sc['canonical_ingredients']:,}",
        IngRows=f"{sc['ingredient_rows']:,}",
        PairsAll=f"{de['cross_brand_pairs_all']:,}", PairsPriced=f"{de['cross_brand_pairs_with_comparable_unit_price']:,}", Categories=str(de["categories"]),
        CloseFive=str(m["jaccard>=0.5"]["pairs"]), CloseSeven=str(m["jaccard>=0.7"]["pairs"]), CloseNine=str(m["jaccard>=0.9"]["pairs"]),
        MedFive=f"{m['jaccard>=0.5']['median_ratio']:.2f}", MedSeven=f"{m['jaccard>=0.7']['median_ratio']:.2f}", MedNine=f"{m['jaccard>=0.9']['median_ratio']:.2f}",
        TwoFive=pct(m["jaccard>=0.5"]["share_ratio_ge_2"]), TwoSeven=pct(m["jaccard>=0.7"]["share_ratio_ge_2"]), TwoNine=pct(m["jaccard>=0.9"]["share_ratio_ge_2"]),
        ThreeSeven=pct(m["jaccard>=0.7"]["share_ratio_ge_3"]), MedAll=f"{m['all_cross_brand_pairs']['median_ratio']:.2f}",
        TwoAll=pct(m["all_cross_brand_pairs"]["share_ratio_ge_2"]), ThreeAll=pct(m["all_cross_brand_pairs"]["share_ratio_ge_3"]),
        CatsSeven=str(m["jaccard>=0.7"]["categories"]), Spearman=f"{de['spearman_jaccard_vs_log_ratio']:.2f}",
        CommonKept=f"{rc['ingredients_kept']:,}", CommonSeven=str(rc["jaccard>=0.7"]["pairs"]), CommonOverlap=pct(rc["overlap_of_close_pairs_with_main"], 0),
        CommonMedSeven=f"{rc['jaccard>=0.7']['median_ratio']:.2f}", TfidfShare=pct(de["tfidf_cosine_on_close_pairs"]["share_ge_0.7"], 0),
        TfidfMed=f"{de['tfidf_cosine_on_close_pairs']['median']:.2f}",
        FamSeven=str(de["robust_families_not_collapsed"]["jaccard>=0.7"]["pairs"]), FamMedSeven=f"{de['robust_families_not_collapsed']['jaccard>=0.7']['median_ratio']:.2f}",
        SameOrder=str(de["order_of_near_identical_lists"]["identical_order"]), TauMed=f"{de['order_of_near_identical_lists']['median_kendall_tau']:.2f}",
        LenClose=f"{de['list_length']['median_close_pairs']:.0f}", LenAll=f"{de['list_length']['median_all']:.0f}",
        BrandsLinked=str(bn["brand_map"]["brands_linked"]), BrandsTotal=str(bn["brand_map"]["brands_total"]), BrandLinks=str(bn["brand_map"]["links"]),
        BrandPairs=str(bn["brand_map"]["pairs"]), BrandGiant=str(bn["brand_map"]["largest_component"]), BrandComponents=str(bn["brand_map"]["components"]),
        CatsTested=str(bn["categories_tested"]), CatsReported=str(bn["categories_reported"]),
        PriceN=f"{pa['sample']['sample_products']:,}", PriceBrands=str(pa["sample"]["brands"]), PriceCells=str(pa["sample"]["categories"]),
        BetweenShare=pct(pa["variance"]["between_brand_share"], 0), HedR=f"{pa['hedonic']['r2']:.3f}", FER=f"{pa['brand_fe_model']['r2']:.3f}",
        SizeB=f"{coef['lsize']['coef']:.3f}", SizeLo=f"{coef['lsize']['ci_low']:.3f}", SizeHi=f"{coef['lsize']['ci_high']:.3f}",
        AntiPct=f"{coef['anti_aging']['pct_diff']:.1f}", AntiLo=f"{coef['anti_aging']['pct_ci'][0]:.1f}", AntiHi=f"{coef['anti_aging']['pct_ci'][1]:.1f}",
        CelebPct=f"{coef['celebrity']['pct_diff']:.1f}", CelebLo=f"{coef['celebrity']['pct_ci'][0]:.1f}", CelebHi=f"{coef['celebrity']['pct_ci'][1]:.1f}",
        CelebIndex=f"{pa['celebrity']['price_level_vs_typical']:.3f}", CelebP=f"{pa['celebrity']['permutation_p_two_sided']:.2f}",
        CelebGroups=str(pa["celebrity"]["founder_groups"]), CelebBrands=str(pa["celebrity"]["brands"]), CelebProducts=str(pa["sample"]["celebrity_products"]),
        LooLo=f"{pa['celebrity']['leave_one_group_out_range'][0]:.3f}", LooHi=f"{pa['celebrity']['leave_one_group_out_range'][1]:.3f}",
        Draws=f"{pa['celebrity']['draws']:,}",
        GroupKnown=pct(oc["product_weighted_operating_group_known"]), VOne=pct(oc["P6_product_weighted_relationship_verified_V1"]),
        Unresolved=str(oc["unresolved_brands"]), UnresolvedProducts=f"{oc['products_in_unresolved_brands']:,}", OwnBrands=str(oc["brands"]),
        PThreeAcc=pct(p13["overall_accuracy"]["rate"]), PFourAcc=pct(p14["overall_accuracy"]["rate"]),
        PFourLo=pct(p14["overall_accuracy"]["wilson95"][0]), PFourHi=pct(p14["overall_accuracy"]["wilson95"][1]),
        PFourW=pct(p14["frequency_weighted_accuracy"]["rate"]), PFourSplit=str(p14["false_split_rate"]["k"]),
        PFourFreq=pct(p14["by_stratum"]["frequent (top decile)"]["rate"]), PFourMid=pct(p14["by_stratum"]["middle"]["rate"]),
        PFourRare=pct(p14["by_stratum"]["rare (appears once)"]["rate"]),
        CloseFiveAll=str(de["all_pairs_counts"]["jaccard>=0.5"]), CloseSevenAll=str(de["all_pairs_counts"]["jaccard>=0.7"]),
        CloseNineAll=str(de["all_pairs_counts"]["jaccard>=0.9"]),
        ErrLo=str(min(cl)), ErrHi=str(max(cl)), ErrOpt=str(ed["no_optional"]["jaccard>=0.7"]["pairs"]), ErrOptLost=str(ed["no_optional"]["base_close_pairs_lost"]),
        ErrOptNew=str(ed["no_optional"]["new_close_pairs"]), ErrCol=str(ed["no_colourants"]["jaccard>=0.7"]["pairs"]), ErrColNew=str(ed["no_colourants"]["new_close_pairs"]),
        ErrRaw=str(ed["raw_strings"]["jaccard>=0.7"]["pairs"]), ErrUnmerged=str(ed["unmerged_1_4"]["jaccard>=0.7"]["pairs"]),
        RelQueries=str(rel["queries"]), RelPairs=str(rel["pairs"]), RelJac=pct(rel["main"]["jaccard"]["p_any"], 0), RelRank=pct(rel["main"]["rank_cosine"]["p_any"], 0),
        RelTfidf=pct(rel["main"]["tfidf_cosine"]["p_any"], 0), RelWJ=pct(rel["main"]["weighted_jaccard"]["p_any"], 0), RelComp=pct(rel["main"]["composite"]["p_any"], 0),
        RelNdcgJac=f"{rel['main']['jaccard']['ndcg']:.2f}", RelNdcgRank=f"{rel['main']['rank_cosine']['ndcg']:.2f}",
        RelDiffLo=f"{rel['p_any_diff_vs_jaccard_95ci']['rank_cosine'][0] * 100:+.0f}".replace("-", "−"), RelDiffHi=f"{rel['p_any_diff_vs_jaccard_95ci']['rank_cosine'][1] * 100:+.0f}",
        RelStabJac=pct(rel["stability_top5_jaccard_overlap"]["jaccard"], 0),
        AntiMin=f"{min(sp_anti):.0f}", AntiMax=f"{max(sp_anti):.0f}", CelebSpecMin=f"{min(sp_cel):+.1f}", CelebSpecMax=f"{max(sp_cel):+.1f}",
        SpotDis=str(sp["disagreements"]), SpotAgree=pct(sp["agreement_raw"], 0), SpotW=pct(sp["agreement_weighted_to_sample"]), SpotKappa=f"{sp['cohens_kappa']:.2f}",
    )
    with open(ROOT / "research/paper/numbers.tex", "w") as f:
        f.write("% Generated by make_assets.py from outputs/. Do not edit by hand.\n")
        for k, v in N.items():
            f.write(f"\\newcommand{{\\n{k}}}{{{v}}}\n")
    print(len(N), "numbers")


if __name__ == "__main__":
    numbers()
