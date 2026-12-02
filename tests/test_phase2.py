import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/ingredients"))
sys.path.insert(0, str(ROOT / "pipelines"))
import engine as E  # noqa: E402
from build_db import parse_size  # noqa: E402

DB = ROOT / "data/processed/gloss_margin.duckdb"


# ---------- ingredient parsing
def test_single_list_parses():
    st, lists = E.parse_raw("['Water, Glycerin, Niacinamide, Phenoxyethanol, Ethylhexylglycerin']")
    assert st == "single" and lists[0].tokens[:2] == ["water", "glycerin"]


def test_commas_inside_parentheses_do_not_split():
    st, lists = E.parse_raw("['Iron Oxides (CI 77491, CI 77492), Mica, Talc, Silica, Dimethicone']")
    assert lists[0].tokens[0] == "iron oxides (ci 77491, ci 77492)"


def test_missing():
    assert E.parse_raw(float("nan"))[0] == "missing"


@pytest.mark.parametrize("tok", ["aqua/water/eau", "water (aqua)", "water\\aqua\\eau", "aqua (water, eau)", "water"])
def test_water_variants_one_canonical(tok):
    m, _ = E.build_mapping([tok, "water"])
    assert m[tok][0] == "water"


def test_no_chaining_between_unrelated_ingredients():
    toks = ["aqua/water/eau", "glycerin", "titanium dioxide (ci 77891)", "glycerin/water"]
    m, _ = E.build_mapping(toks)
    assert m["glycerin"][0] != m["aqua/water/eau"][0]
    assert m["titanium dioxide (ci 77891)"][0] == "CI 77891"


def test_aroma_is_flavour_not_fragrance():
    m, _ = E.build_mapping(["aroma", "parfum (fragrance)"])
    assert m["aroma"][0] == "flavor" and m["parfum (fragrance)"][0] == "fragrance"


def test_multi_ci_expands():
    m, _ = E.build_mapping(["iron oxides (ci 77491, ci 77492, ci 77499)"])
    out = E.canonical_list("iron oxides (ci 77491, ci 77492, ci 77499)", m)
    assert [c for c, _, _ in out] == ["CI 77491", "CI 77492", "CI 77499"]


def test_plain_pigment_name_joins_ci():
    toks = ["titanium dioxide (ci 77891)"] * 3 + ["titanium dioxide"]
    m, _ = E.build_mapping(toks)
    assert m["titanium dioxide"][0] == m["titanium dioxide (ci 77891)"][0]


def test_bare_ci_numbers_expand():
    m, _ = E.build_mapping(["iron oxides (ci 77492, 77491, 77499)"])
    assert [c for c, _, _ in E.canonical_list("iron oxides (ci 77492, 77491, 77499)", m)] == ["CI 77491", "CI 77492", "CI 77499"]


def test_marketing_text_dropped():
    m, _ = E.build_mapping(["shade 132", "supports a balanced skin microbiome for a healthy skin barrier"])
    assert all(v[0] is None for v in m.values())


def test_malformed_dropped():
    m, _ = E.build_mapping(["(±): ci 77491", "15"])
    assert m["15"][0] is None


# ---------- units
def test_sizes():
    assert parse_size("1.7 oz/ 50 mL") == (50.0, "ml", "parsed")
    assert parse_size("0.25 kg")[0] == 250.0
    assert parse_size("1 oz")[2] == "no_metric_unit"
    assert parse_size(None)[2] == "missing"


# ---------- database
@pytest.fixture(scope="module")
def con():
    if not DB.exists():
        pytest.skip("run pipelines/build_db.py first")
    return duckdb.connect(str(DB), read_only=True)


def test_schema_tables(con):
    names = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    for t in ["products", "product_prices", "ingredients", "product_ingredients", "brands", "ownership_history",
              "transactions", "purchase_price_allocations", "research_outputs", "sources"]:
        assert t in names


def test_fragrance_excluded_only_from_similarity(con):
    assert con.execute("SELECT COUNT(*) FROM products WHERE is_fragrance AND in_similarity_sample").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM products WHERE is_fragrance").fetchone()[0] > 0  # retained in data


def test_referential_integrity(con):
    assert con.execute("SELECT COUNT(*) FROM product_ingredients a LEFT JOIN products p USING(product_id) WHERE p.product_id IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM product_ingredients a LEFT JOIN ingredients b USING(ingredient_id) WHERE b.ingredient_id IS NULL").fetchone()[0] == 0


def test_ppa_reconciles(con):
    df = con.execute("SELECT * FROM purchase_price_allocations").df()
    for _, g in df.groupby("transaction_id"):
        comp = g[g.row_role == "component"].disclosed_amount_usd_m.sum()
        tot = g[g.row_role == "total_value"].disclosed_amount_usd_m.iloc[0]
        assert abs(comp - tot) < 0.05


def test_kylie_nci_bridge(con):
    df = con.execute("SELECT line_item, disclosed_amount_usd_m v FROM purchase_price_allocations WHERE transaction_id='T_COTY_KYLIE'").df().set_index("line_item").v
    assert abs(df["Total value"] - df["Noncontrolling interest"] - df["Total purchase price"]) < 0.05


def test_tom_ford_not_owned_at_snapshot(con):
    rows = con.execute("SELECT relationship_type, effective_start_date FROM ownership_history WHERE brand_name='TOM FORD' AND relationship_type='full ownership'").fetchall()
    assert rows and all(str(s) >= "2023-04" for _, s in rows)


def test_every_ownership_row_has_a_source(con):
    assert con.execute("SELECT COUNT(*) FROM ownership_history WHERE source_id IS NULL AND relationship_type <> 'unresolved ownership'").fetchone()[0] == 0


def test_tom_ford_is_licence_at_snapshot(con):
    r = con.execute("SELECT relationship_type FROM ownership_history WHERE brand_name='TOM FORD' AND valid_at_snapshot").fetchall()
    assert r == [("licensing arrangement",)]


def test_dr_dennis_gross_not_shiseido_at_snapshot(con):
    r = con.execute("SELECT relationship_type, operating_group FROM ownership_history WHERE brand_name='Dr. Dennis Gross Skincare' AND valid_at_snapshot").fetchone()
    assert r[0] == "unresolved ownership" and r[1] is None


def test_fenty_brands_share_founder_group_not_brand_id(con):
    r = con.execute("SELECT brand_id, founder_group_id FROM brands WHERE brand_name IN ('Fenty Beauty by Rihanna','Fenty Skin')").fetchall()
    assert len({a for a, _ in r}) == 2 and len({b for _, b in r}) == 1


def test_lip_harmonisation_keeps_original_fields(con):
    r = con.execute("SELECT COUNT(*), COUNT(DISTINCT primary_category) FROM products WHERE harmonised_category='Lip Balms & Treatments'").fetchone()
    assert r[0] > 0 and r[1] == 2
    assert con.execute("SELECT COUNT(*) FROM products WHERE harmonised_category='Lip Balms & Treatments' AND regexp_matches(lower(product_name),'scrub|exfoliat')").fetchone()[0] == 0


def test_duplicates_are_not_variants(con):
    assert con.execute("SELECT COUNT(*) FROM products WHERE duplicate_observation AND size_or_price_variant").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM products WHERE duplicate_observation AND in_unit_price_sample").fetchone()[0] == 0
