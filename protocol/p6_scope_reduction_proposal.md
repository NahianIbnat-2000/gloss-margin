# P6 status and formal scope-reduction proposal (for Nahian's approval)

Status: **P6 not passed.** The 90% threshold is unchanged. **Option 1 approved by Nahian on 2026-12-02 (D29).** Analyses that required P6 are dropped, not run on a lower threshold.

## Coverage at the March 2023 snapshot (source: `outputs/audit/ownership_coverage.json`)
| Measure | Value |
|---|---|
| Product-weighted, relationship type verified, V1 evidence only (the P6 measure) | 39.1% |
| Product-weighted, relationship type verified, V1 or V2 | 41.8% |
| Product-weighted, operating group known (owner, or licensee) | 44.7% |
| Brand-weighted, relationship verified (V1 or V2) / operating group known | 22.7% / 25.3% |
| Controlling or full ownership (product-weighted) | 37.9% |
| Licensing arrangements | 3.9% |
| Minority investment / joint venture verified | 0% / 0% |
| Unresolved brands / products in them | 235 / 4,940 |
| Categories (50+ products) with operating-group coverage at or above 75% / 90% | 0 / 0 (best: Cologne 74.8%) |

Within the largest brands coverage is still short: brands with 50+ products hold 42% of products and 69.2% of them are verified.

## Why the gap is structural
The remaining products sit in about 235 brands. Most are small private companies. Official sources rarely state that a private brand has no parent, so "independently owned business" can almost never be evidenced to the protocol's standard, and the rule forbids coding unresolved brands as independent. Even after the next round of official sources below, coverage is projected at about 46% (the eleven brands listed hold 613 products, 7.2 points).

## Concentration bounds show the cost of the gap
Assortment HHI (shares of product listings, not sales) under two extreme assumptions about unresolved brands: each unresolved brand its own firm (lower bound) versus all of them belonging to the category's largest identified group (upper bound). Foundation: 1,131 to 3,800. Lipstick: 917 to 3,145. Cologne: 1,686 to 3,828. The bounds straddle the conventional "unconcentrated" and "highly concentrated" ranges in every category, so no concentration conclusion is defensible now.

## Options
1. **Recommended: narrow the ownership module.**
   - Keep: a verified portfolio map (which groups operate which brands, owned vs licensed, with sources); the acquisition case studies; descriptive comparisons labelled "verified group-affiliated" vs "not verified as group-affiliated" (never "independent").
   - Report assortment HHI only as lower/upper bounds, and only for categories whose operating-group coverage reaches 75%; today that is none, so HHI is not reported.
   - Drop: any statement about market concentration or market power from ownership.
2. Keep the full module and the 90% target, and research ~235 brands one by one from official brand and press sources. Large effort; independence evidence will stay weak for most brands.
3. Redefine the P6 population (for example, brands with 50+ products) and apply 90% within it. Today 69.2%; would still need about 20 more brands verified.

## Next official sources (independent of the decision above)
SEC (once `SEC_USER_AGENT` is set): Procter & Gamble 10-K FY2023 (OUAI, First Aid Beauty), Helen of Troy 10-K FY2023 (Drybar, Curlsmith), Waldencast 20-F 2022 (Milk Makeup), Edgewell 10-K FY2022 (Jack Black).
Non-SEC, need allowed websites: KOSÉ IR (tarte), L'Occitane International annual report FY2023 (Sol de Janeiro), Clarins Group and Chanel Limited published results (Clarins, CHANEL; both private, so independence evidence may still be weak).
