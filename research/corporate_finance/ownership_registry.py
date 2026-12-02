"""Ownership registry as of the product snapshot (2023-03). Every row cites an official source.

relationship_type (fixed vocabulary): full ownership | controlling ownership | minority investment | joint venture |
licensing arrangement | distribution relationship | independently owned business | unresolved ownership

operating_group: the group that runs the brand's beauty business at the snapshot (owner, or licensee for a licence).
It can be known while relationship_type is unresolved (e.g. a portfolio brand whose licence status is not disclosed).

evidence_level: V1 = official document dated close to the snapshot that names the relationship;
V2 = official announcement before the snapshot plus later official listing, with no disposal found;
none = no qualifying evidence (row is unresolved).
"""
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAP = "2023-03"

SOURCES = [
    ("SRC_EL_10K_FY2022", "The Estée Lauder Companies Inc. Form 10-K FY ended 2022-06-30", "U.S. SEC EDGAR", "https://www.sec.gov/Archives/edgar/data/1001250/000100125022000122/el-20220630.htm", "2022-08-24"),
    ("SRC_EL_10K_FY2023", "The Estée Lauder Companies Inc. Form 10-K FY ended 2023-06-30", "U.S. SEC EDGAR", "https://www.sec.gov/Archives/edgar/data/1001250/000100125023000112/el-20230630.htm", "2023-08-18"),
    ("SRC_COTY_10K_FY2022", "Coty Inc. Form 10-K FY ended 2022-06-30", "U.S. SEC EDGAR", "https://www.sec.gov/Archives/edgar/data/1024305/000102430522000053/coty-20220630.htm", "2022-08-25"),
    ("SRC_COTY_10K_FY2023", "Coty Inc. Form 10-K FY ended 2023-06-30", "U.S. SEC EDGAR", "https://www.sec.gov/Archives/edgar/data/1024305/000102430523000060/coty-20230630.htm", "2023-08-22"),
    ("SRC_LVMH_AR2022", "LVMH 2022 Annual Report (copy hosted by a third party; same document as lvmh.com)", "LVMH", "https://files-scs.pstatic.net/2023/04/27/X0wwa69hbr/lvmh_2022_annual-report.pdf", "2023"),
    ("SRC_LOREAL_URD2022", "L'Oréal 2022 Universal Registration Document, section 1 (filed with AMF 2023-03-16)", "L'Oréal", "https://loreal-finance.com/eng/2022-universal-registration-document/en/article/264", "2023-03-16"),
    ("SRC_LOREAL_AR2022_STRATEGY", "L'Oréal Annual Report 2022: acquisitions and licences timeline", "L'Oréal", "https://www.loreal-finance.com/en/annual-report-2022/strategy/", "2023-03"),
    ("SRC_LOREAL_AR2022_PPD", "L'Oréal Annual Report 2022: message from the President, Professional Products", "L'Oréal", "https://loreal-finance.com/en/annual-report-2022/script-message-from-omar-hajeri", "2023-03"),
    ("SRC_SHISEIDO_IR2022", "Shiseido Integrated Report 2022 (fiscal year ended 2022-12-31)", "Shiseido", "https://corp.shiseido.com/report/en/2022/pdf/report-en.pdf", "2023-04"),
    ("SRC_ADVENT_ORVEON_2021", "Advent International: launch of Orveon, closing of agreement with Shiseido Americas (closed 2021-12-06)", "Advent International", "https://www.adventinternational.com/?p=16899", "2021-12-07"),
    ("SRC_SHISEIDO_DDG_2023", "Shiseido to acquire Dr. Dennis Gross Skincare (announced 2023-12-23; completed Feb 2024)", "Shiseido", "https://corp.shiseido.com/en/news/detail.html?n=00000000003741", "2023-12-23"),
    ("SRC_PUIG_AR2022", "Puig Annual Report 2022 (portfolio table p.12; acquisitions pp.14-15, 22)", "Puig", "https://uploads.puig.com/uploads/Puig_2022_annual_report_ENG_f230274dfd.pdf", "2023-03"),
    ("SRC_PUIG_FR2022", "Puig Financial Results 2022 press release ('its own brands ... Paco Rabanne and Carolina Herrera')", "Puig", "https://uploads.puig.com/uploads/Puig_Financial_Results_2022_ENG_2ef70820df.pdf", "2023-03-23"),
    ("SRC_UNILEVER_PRESTIGE_2022", "Unilever: What lies behind our fast-growing Prestige Beauty business (nine brands)", "Unilever", "https://www.unilever.com/news/news-search/2022/what-lies-behind-our-fastgrowing-prestige-beauty-business/", "2022-12-13"),
    ("SRC_UNILEVER_20F_FY2022", "Unilever PLC Form 20-F FY2022, note 21 (Nutrafol 80% from 2022-07-07)", "U.S. SEC EDGAR", "https://www.sec.gov/Archives/edgar/data/217410/000021741023000016/ul-20221231.htm", "2023-03"),
    ("SRC_AP_TATAHARPER_2022", "Amorepacific announces acquisition of Tata Harper (closing expected early Q4 2022)", "Amorepacific", "https://www.apgroup.com/int/en/news/1330849_19469.html", "2022-09-01"),
    ("SRC_AP_BRANDS", "Amorepacific brands page (current, undated)", "Amorepacific", "https://www.apgroup.com/int/en/brands/brands.html", "retrieved 2026-12-02"),
    ("SRC_KAO_ORIBE_2018", "Kao acquires Oribe Hair Care from Luxury Brand Partners", "Kao", "https://www.kao.com/emea/en/news/2018/01/kao-oribe-hair-care-luxury-brand", "2018-01"),
]

R = []


def add(brand, group, rel, level, src, quote, stake=None, start=None, end=None, entity=None, operating=None, note=""):
    R.append(dict(brand_name=brand, ultimate_parent=group if rel not in ("licensing arrangement", "unresolved ownership") else None,
                  operating_group=operating if operating is not None else group, intermediate_entity=entity,
                  relationship_type=rel, ownership_percentage_where_disclosed=stake, effective_start_date=start,
                  effective_end_date=end, evidence_level=level, source_id=src, evidence_quote=quote, notes=note))


EL = ("SRC_EL_10K_FY2022;SRC_EL_10K_FY2023")
for b in ["Estée Lauder", "CLINIQUE", "Origins", "Bobbi Brown", "La Mer", "Jo Malone London", "Bumble and bumble", "Smashbox", "Too Faced", "KILIAN Paris"]:
    add(b, "The Estée Lauder Companies Inc.", "controlling ownership", "V1", EL, "Named as a company brand in Item 1 (Business), FY2022 and FY2023", note="stake not disclosed per brand")
add("Dr. Jart+", "The Estée Lauder Companies Inc.", "full ownership", "V1", EL, "acquired the remaining interest ... Have & Be Co. Ltd. (i.e. Dr.Jart+)", stake=100, entity="Have & Be Co. Ltd.")
add("The Ordinary", "The Estée Lauder Companies Inc.", "controlling ownership", "V1", EL, "increased investment in DECIEM to approximately 76%", stake=76, entity="DECIEM Beauty Group Inc.")
add("AERIN", None, "licensing arrangement", "V1", EL, "we are also the global licensee of brand names ... including tom ford and aerin", operating="The Estée Lauder Companies Inc.", note="licensee; brand owner not EL")
add("TOM FORD", None, "licensing arrangement", "V1", EL, "in 2005, we entered into a license agreement ... tom ford brand", start="2005", end="2023-04-27", operating="The Estée Lauder Companies Inc.")
add("TOM FORD", "The Estée Lauder Companies Inc.", "full ownership", "V1", "SRC_EL_10K_FY2023", "on April 28, 2023, the Company acquired 100% of the equity interests in 001 Del LLC", stake=100, start="2023-04-28", note="after snapshot; not used at 2023-03")
CO = "SRC_COTY_10K_FY2022;SRC_COTY_10K_FY2023"
add("philosophy", "Coty Inc.", "controlling ownership", "V1", CO, "brand chart: '* indicates an owned beauty brand' (philosophy*)")
for b in ["Gucci", "BURBERRY", "Chloé", "Calvin Klein", "Marc Jacobs Fragrances"]:
    add(b, None, "licensing arrangement", "V1", CO, "listed in brand chart without * (not an owned brand)", operating="Coty Inc.")

LV = "SRC_LVMH_AR2022"
for b in ["Dior", "GUERLAIN", "Givenchy"]:
    add(b, "LVMH Moët Hennessy Louis Vuitton SE", "controlling ownership", "V1", LV, "portfolio of world-famous French brands: Christian Dior, Guerlain, Givenchy and Kenzo", note="perfumes and cosmetics businesses")
for b in ["Benefit Cosmetics", "fresh", "MAKE UP FOR EVER", "Acqua di Parma", "KVD Beauty"]:
    add(b, "LVMH Moët Hennessy Louis Vuitton SE", "controlling ownership", "V1", LV, "The Group also owns other beauty brands: Benefit, Fresh, Acqua di Parma, ... Make Up For Ever, ... KVD Vegan Beauty")
add("OLEHENRIKSEN", "LVMH Moët Hennessy Louis Vuitton SE", "controlling ownership", "V2", LV, "listed in the Maisons' history timeline (1975 Ole Henriksen)", note="not in the 'also owns' sentence; weaker evidence")
add("Fenty Beauty by Rihanna", None, "unresolved ownership", "V1", LV, "The Group also owns other beauty brands: ... Fenty Beauty by Rihanna", operating="LVMH Moët Hennessy Louis Vuitton SE",
    note="LVMH reports the brand as owned but discloses no stake; joint-venture terms with the founder are not disclosed in official sources reviewed. Group affiliation verified, relationship type not.")
add("SEPHORA COLLECTION", "LVMH Moët Hennessy Louis Vuitton SE", "controlling ownership", "V1", LV, "Selective Retailing ... comprises Sephora", entity="Sephora (retailer private label)")
add("Sephora Favorites", None, "distribution relationship", "V1", LV, "retailer-assembled sets of third-party brands sold by Sephora", operating="LVMH Moët Hennessy Louis Vuitton SE", note="multi-brand kits; not a brand owner")

LO = "SRC_LOREAL_URD2022"
for b in ["Lancôme", "Kiehl's Since 1851", "shu uemura", "IT Cosmetics", "Urban Decay", "Mugler", "Azzaro"]:
    add(b, "L'Oréal S.A.", "controlling ownership", "V1", LO, "L'Oréal Luxe portfolio: Lancôme, Kiehl's, ..., Shu Uemura, IT Cosmetics, Urban Decay, ..., Mugler, ..., Azzaro")
for b in ["Kérastase", "Pureology", "L'Oreal Professionnel"]:
    add(b, "L'Oréal S.A.", "controlling ownership", "V1", LO, "Professional Products portfolio: L'Oréal Professionnel, Kérastase, Redken, Matrix and PureOlogy")
add("Mizani", "L'Oréal S.A.", "controlling ownership", "V1", "SRC_LOREAL_AR2022_PPD", "From Kerastase and L'Oréal Professionnel to ... Mizani and Pulp Riot, we have the strongest portfolio")
add("Youth To The People", "L'Oréal S.A.", "controlling ownership", "V1", "SRC_LOREAL_AR2022_STRATEGY", "acquisitions timeline: 2021 Takami • Youth To The People", start="2021")
add("Atelier Cologne", "L'Oréal S.A.", "controlling ownership", "V1", "SRC_LOREAL_AR2022_STRATEGY", "acquisitions timeline: 2016 ... Atelier Cologne", start="2016")
add("Armani Beauty", None, "licensing arrangement", "V1", "SRC_LOREAL_AR2022_STRATEGY", "2018: Giorgio Armani licence renewal", operating="L'Oréal S.A.")
add("Prada", None, "licensing arrangement", "V1", "SRC_LOREAL_AR2022_STRATEGY", "2020: Prada licence agreement", operating="L'Oréal S.A.")
for b in ["Yves Saint Laurent", "Valentino", "Ralph Lauren", "Viktor&Rolf", "Maison Margiela"]:
    add(b, None, "unresolved ownership", "V1", LO, "named in the L'Oréal Luxe portfolio; ownership vs licence not stated in sources reviewed", operating="L'Oréal S.A.",
        note="operating group verified; relationship type unresolved")

SH = "SRC_SHISEIDO_IR2022"
for b in ["Shiseido", "NARS", "Drunk Elephant"]:
    add(b, "Shiseido Company, Limited", "controlling ownership", "V1", SH, "core brands SHISEIDO, Clé de Peau Beauté, NARS, and Drunk Elephant")
add("Narciso Rodriguez", None, "unresolved ownership", "V1", SH, "NARS and narciso rodriguez sustained robust global growth", operating="Shiseido Company, Limited", note="fragrance brand; licence status not stated")
for b in ["Laura Mercier", "bareMinerals", "Buxom"]:
    add(b, "Advent International (Orveon)", "controlling ownership", "V1", "SRC_ADVENT_ORVEON_2021", "Orveon has acquired ... bareMinerals, BUXOM and Laura Mercier ... closed on December 6, 2021", start="2021-12-06", entity="Orveon")
add("Dr. Dennis Gross Skincare", None, "unresolved ownership", "none", "SRC_SHISEIDO_DDG_2023", "Shiseido acquisition announced 2023-12-23, after the snapshot; owner at 2023-03 not verified", operating=None,
    note="must not be coded as Shiseido at the snapshot")

PU = "SRC_PUIG_AR2022"
add("Charlotte Tilbury", "Puig Brands, S.A.", "controlling ownership", "V1", PU, "Puig acquires a majority stake in Charlotte Tilbury", note="majority; exact % not stated")
for b in ["Carolina Herrera", "Paco Rabanne"]:
    add(b, "Puig Brands, S.A.", "controlling ownership", "V1", "SRC_PUIG_FR2022", "the strength of its own brands, with two of them, Paco Rabanne and Carolina Herrera, in the global top 10")
add("Christian Louboutin", None, "unresolved ownership", "V1", PU, "listed in Puig 'Niche' portfolio; colour key separating owned brands from licences not legible", operating="Puig Brands, S.A.")
add("Dr. Barbara Sturm", None, "unresolved ownership", "none", PU, "not in Puig's 2022 portfolio table; owner at 2023-03 not verified")

UN = "SRC_UNILEVER_PRESTIGE_2022"
for b in ["Dermalogica", "Murad", "Kate Somerville", "Paula's Choice", "REN Clean Skincare", "Hourglass", "Tatcha", "Living Proof"]:
    add(b, "Unilever PLC", "controlling ownership", "V1", UN, "one of nine brands that make up Unilever's Prestige Beauty business", note="stake not disclosed per brand")
add("Nutrafol", "Unilever PLC", "controlling ownership", "V1", "SRC_UNILEVER_20F_FY2022", "Acquired a further 67% of Nutraceutical Wellness, Inc. (Nutrafol) bringing total investment to 80%", stake=80, start="2022-07-07", entity="Nutraceutical Wellness, Inc.")

for b in ["LANEIGE", "Sulwhasoo", "innisfree"]:
    add(b, "Amorepacific Corporation", "controlling ownership", "V2", "SRC_AP_BRANDS", "listed on Amorepacific brands page (current, undated); group house brand, no disposal found", note="no dated official document reviewed")
add("Tata Harper", "Amorepacific Corporation", "full ownership", "V2", "SRC_AP_TATAHARPER_2022", "definitive agreement to acquire Tata's Natural Alchemy ... closing expected early 4Q 2022", stake=100, start="2022-Q4", entity="Tata's Natural Alchemy, LLC",
    note="closing date not confirmed in an official source reviewed")
add("Oribe", "Kao Corporation", "full ownership", "V2", "SRC_KAO_ORIBE_2018", "Kao USA ... signed an agreement to acquire Oribe Hair Care, LLC", entity="Kao USA Inc.", start="2018",
    note="stake implied by acquisition of the LLC; continuity to 2023 from no disposal found")


def at_snapshot(df):
    s = df.effective_start_date.fillna("0000").astype(str)
    e = df.effective_end_date.fillna("9999").astype(str)
    return df[(s.str[:7] <= SNAP) & (e.str[:7] >= SNAP)]


def build():
    d = pd.read_csv(ROOT / "data/raw/product_info.csv")
    bid = d.drop_duplicates("brand_name").set_index("brand_name").brand_id
    o = pd.DataFrame(R)
    missing = set(o.brand_name) - set(bid.index)
    assert not missing, missing
    o.insert(0, "brand_id", o.brand_name.map(bid))
    o["valid_at_snapshot"] = o.index.isin(at_snapshot(o).index)
    o["verification_status"] = o.evidence_level.map({"V1": "verified: official document near snapshot",
                                                     "V2": "verified with caveat: official announcement or undated official listing",
                                                     "none": "not verified"})
    # every Sephora brand gets exactly one snapshot row; brands without evidence are explicitly unresolved
    snap = o[o.valid_at_snapshot]
    rest = sorted(set(bid.index) - set(snap.brand_name))
    filler = pd.DataFrame(dict(brand_id=[bid[b] for b in rest], brand_name=rest, relationship_type="unresolved ownership",
                               evidence_level="none", verification_status="not yet researched", valid_at_snapshot=True))
    full = pd.concat([o, filler], ignore_index=True)
    full.to_csv(ROOT / "data/reference/ownership_history.csv", index=False)
    src = pd.read_csv(ROOT / "data/reference/sources.csv", dtype=str)
    new = pd.DataFrame(SOURCES, columns=["source_id", "title", "publisher", "url", "published"]).assign(
        source_type="official corporate disclosure", retrieved="2026-12-02", licence="publisher terms")
    src = pd.concat([src[~src.source_id.isin(new.source_id)], new], ignore_index=True)
    src.to_csv(ROOT / "data/reference/sources.csv", index=False)
    return full


if __name__ == "__main__":
    f = build()
    print(f[f.valid_at_snapshot].relationship_type.value_counts())
