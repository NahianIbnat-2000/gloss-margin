"""LaTeX table bodies generated from outputs (no hand-typed numbers)."""
import json
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "research/paper"
esc = lambda s: str(s).replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")

# near-identical pairs
d = pd.read_csv(ROOT / "outputs/tables/dupe_close_pairs.csv")
d = d[d.jaccard >= .9]
con = duckdb.connect(str(ROOT / "data/processed/gloss_margin.duckdb"), read_only=True)
lp = con.execute("SELECT product_id, listed_price FROM product_prices").df().drop_duplicates("product_id").set_index("product_id").listed_price
rows = [f"{esc(r.harmonised_category_a)} & {esc(r.brand_name_a)} (\\${lp[r.a]:.0f}) & {esc(r.brand_name_b)} (\\${lp[r.b]:.0f}) & {r.jaccard*100:.0f} & {r.ratio:.2f} \\\\"
        for r in d.itertuples()]
(P / "t_pairs.tex").write_text("\n".join(rows))

# clusters
r = json.load(open(ROOT / "outputs/tables/beauty_network.json"))
rows, last = [], None
for c in sorted(r["clusters"], key=lambda c: (c["category"], -c["products"])):
    cat = esc(c["category"]) if c["category"] != last else ""
    last = c["category"]
    ing = "; ".join(f"{esc(g['name'])} ({g['share_in_cluster']*100:.0f} vs {g['share_in_category']*100:.0f})" for g in c["defining_ingredients"][:3])
    rows.append(f"{cat} & {c['products']} & {c['brands']} & {ing} \\\\")
(P / "t_clusters.tex").write_text("\n".join(rows))

# ownership by operating group
o = con.execute("""SELECT o.operating_group g,
   SUM(CASE WHEN o.relationship_type IN ('controlling ownership','full ownership') THEN 1 ELSE 0 END) owned,
   SUM(CASE WHEN o.relationship_type='licensing arrangement' THEN 1 ELSE 0 END) lic,
   SUM(CASE WHEN o.relationship_type NOT IN ('controlling ownership','full ownership','licensing arrangement') THEN 1 ELSE 0 END) other,
   COUNT(*) n, COUNT(DISTINCT p.brand_id) brands
   FROM products p JOIN ownership_history o ON o.brand_id=p.brand_id AND o.valid_at_snapshot
   WHERE o.operating_group IS NOT NULL GROUP BY 1 ORDER BY n DESC""").df()
tot = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
rows = [f"{esc(x.g)} & {x.brands} & {x.n:,} & {x.n/tot*100:.1f} & {int(x.owned):,} & {int(x.lic):,} & {int(x.other):,} \\\\" for x in o.itertuples()]
rows.append(f"\\midrule All with a known operating group & {o.brands.sum()} & {o.n.sum():,} & {o.n.sum()/tot*100:.1f} & {int(o.owned.sum()):,} & {int(o.lic.sum()):,} & {int(o.other.sum()):,} \\\\")
(P / "t_owner.tex").write_text("\n".join(rows))

# PPA
tx = pd.read_csv(ROOT / "data/reference/transactions_accounting_summary.csv").set_index("transaction_id")
lab = {"T_COTY_KYLIE": "Kylie Cosmetics (Coty)", "T_ELF_NATURIUM": "Naturium (e.l.f.)", "T_ELF_RHODE": "rhode (e.l.f.)\\tnote{a}"}
rows = []
for k, n in lab.items():
    x = tx.loc[k]
    rows.append(f"{n} & {x.completion_date} & {x.interest_acquired.replace('%','\\%')} & {x.denominator_usd_m:,.1f} & {x.goodwill_share*100:.1f} & {x.contract_related_share*100:.1f} & {x.trademark_share*100:.1f} & {x.customer_share*100:.1f} \\\\")
(P / "t_ppa.tex").write_text("\n".join(rows))
con.close()
print("tables ok", len(d), len(r["clusters"]), len(o))
