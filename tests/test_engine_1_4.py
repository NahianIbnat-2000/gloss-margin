import sys
sys.path.insert(0, "research/ingredients")
import engine as E


def m(tokens):
    mp, _ = E.build_mapping(tokens)
    return lambda t: [c for c, _, _ in E.canonical_list(t, mp)]


BASE = ["glycerin"] * 300 + ["citronellol"] * 300 + ["tocopherol"] * 300 + ["methylparaben"] * 300 + \
       ["zea mays (corn) starch"] * 10 + ["camellia sinensis (white tea) extract"] * 10 + ["octocrylene"] * 50 + \
       ["propanediol"] * 50 + ["glyceryl caprylate"] * 50 + ["helianthus annuus seed oil"] * 20 + ["mica"] * 50 + \
       ["punica granatum (pomegranate) fruit ferment extract"] * 6 + ["lactobacillus"] * 6


def test_repairs():
    f = m(BASE + ["glycerin usp", "zea mays (corn/blé) starch", "sunscreen octocrylene",
                  "kernel oil (and) propanediol (and) glyceryl caprylate", "sunflower) helianthus annuus seed oil",
                  "lorelei: mica", "shades: champagne glow", "d1"])
    assert f("glycerin usp") == ["glycerin"]
    assert f("zea mays (corn/blé) starch") == ["zea mays (corn) starch"]
    assert f("sunscreen octocrylene") == ["octocrylene"]
    assert f("kernel oil (and) propanediol (and) glyceryl caprylate") == ["propanediol", "glyceryl caprylate"]
    assert f("sunflower) helianthus annuus seed oil") == ["helianthus annuus seed oil"]
    assert f("lorelei: mica") == ["mica"]
    assert f("shades: champagne glow") == [] and f("d1") == []


def test_guards_against_false_merges():
    f = m(BASE + ["citronellal", "tocopheryl", "ethylparaben", "camellia sinensis (green tea) extract",
                  "lactobacillus/punica granatum (pomegranate) fruit ferment extract", "terpineol allergens: citronellol"])
    assert f("citronellal") == ["citronellal"]            # different chemical, not a typo of citronellol
    assert f("tocopheryl") == ["tocopheryl"]
    assert f("ethylparaben") == ["ethylparaben"]          # first letters never edited
    assert f("camellia sinensis (green tea) extract") != ["camellia sinensis (white tea) extract"]
    assert f("lactobacillus/punica granatum (pomegranate) fruit ferment extract") != ["lactobacillus"]
    assert f("terpineol allergens: citronellol") != ["citronellol"]
