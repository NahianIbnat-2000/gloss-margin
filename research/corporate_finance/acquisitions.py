"""Per-transaction accounting summary from the reconciled PPA lines (case evidence, not a statistical sample).

Denominator for every allocation share: the 100% acquisition-date value recognised in the PPA table
(= consideration transferred + fair value of non-controlling interest + fair value of any previously held interest).
For Coty/King Kylie this is the 'Total value' of USD 812.9m (600.0 consideration + 212.9 NCI). For e.l.f. deals
(100% acquired, no NCI) it equals the total purchase price.
Contract-related assets (Coty's collaboration and licence agreements with the founder) are reported separately and
are never added to trademarks / trade names.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

META = {
    "T_COTY_KYLIE": dict(acquirer="Coty Inc.", target="King Kylie LLC (Kylie Cosmetics)", announcement_date="2019-11-18",
                         completion_date="2020-01-06", interest_acquired="51%", consideration_usd_m=600.0, nci_usd_m=212.9,
                         consideration_form="cash",
                         measurement_basis="ASC 805 acquisition method; NCI at fair value using an income approach (Level 3)",
                         accounting_status="final (measurement-period adjustments recorded Q4 FY2020)",
                         filing="Coty 10-K FY2020 (acc. 0001024305-20-000084), business combinations note"),
    "T_ELF_NATURIUM": dict(acquirer="e.l.f. Beauty, Inc.", target="Naturium LLC and TCB-N Prelude Blocker Corp.", announcement_date="not verified in filings reviewed",
                           completion_date="2023-10-04", interest_acquired="100%", consideration_usd_m=333.038, nci_usd_m=0.0,
                           consideration_form="cash 275.266 + stock 57.772",
                           measurement_basis="ASC 805 acquisition method; stock at opening price on acquisition date; intangibles Level 3",
                           accounting_status="final (finalised quarter ended 2024-09-30)",
                           filing="e.l.f. 10-K FY2024 (preliminary, acc. 0001600033-24-000020); 10-K FY2026 (final, acc. 0001600033-26-000020)"),
    "T_ELF_RHODE": dict(acquirer="e.l.f. Beauty, Inc.", target="HRBeauty LLC (rhode)", announcement_date="2025-05-28 (merger agreement date)",
                        completion_date="2025-08-05", interest_acquired="100%", consideration_usd_m=897.527, nci_usd_m=0.0,
                        consideration_form="cash 590.149 + stock 300.278 + earnout fair value 7.1 (max 200 cash; remeasured 64.7 at 2026-03-31 and 98.5 at 2026-09-30)",
                        measurement_basis="ASC 805 acquisition method; earnout at fair value via Monte Carlo simulation; intangibles Level 3",
                        accounting_status="final (finalised quarter ended 2026-06-30, unchanged from the preliminary 10-K FY2026 figures; 10-Q for quarter ended 2026-09-30)",
                        filing="e.l.f. 10-K FY2026 (acc. 0001600033-26-000020); 10-Q quarter ended 2026-09-30 (acc. 0001600033-26-000050)"),
}


def summarise():
    p = pd.read_csv(ROOT / "data/reference/purchase_price_allocations.csv")
    rows = []
    for t, g in p.groupby("transaction_id"):
        denom = g[g.row_role == "total_value"].disclosed_amount_usd_m.iloc[0]
        cls = g.asset_class.fillna("")
        amt = lambda m: float(g[m].disclosed_amount_usd_m.sum())
        lives = "; ".join(f"{r.line_item}: {int(r.useful_life_years) if float(r.useful_life_years).is_integer() else r.useful_life_years} yrs"
                          for r in g.itertuples() if pd.notna(r.useful_life_years))
        gw, ii = amt(cls.eq("goodwill")), amt(cls.str.startswith("identifiable"))
        con, tm, cu = amt(cls.str.contains("contract")), amt(cls.str.contains("trademark")), amt(cls.str.contains("customer"))
        rows.append(dict(transaction_id=t, **META[t], denominator="100% acquisition-date value in PPA table",
                         denominator_usd_m=denom, goodwill_usd_m=gw, identifiable_intangibles_usd_m=ii,
                         contract_related_usd_m=con, trademarks_trade_names_usd_m=tm, customer_relationships_usd_m=cu,
                         goodwill_share=round(gw / denom, 4), identifiable_intangibles_share=round(ii / denom, 4),
                         contract_related_share=round(con / denom, 4), trademark_share=round(tm / denom, 4),
                         customer_share=round(cu / denom, 4), useful_lives=lives))
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "data/reference/transactions_accounting_summary.csv", index=False)
    return df


if __name__ == "__main__":
    print(summarise()[["transaction_id", "denominator_usd_m", "goodwill_share", "contract_related_share", "trademark_share", "customer_share", "useful_lives"]].to_string())
