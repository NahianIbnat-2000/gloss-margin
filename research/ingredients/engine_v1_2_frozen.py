"""Ingredient entity resolution for Gloss Margin.

Raw strings are never modified; every mapping records method and confidence.
Pipeline: fragments -> variant lists -> tokens -> name alternatives -> synonym clusters -> canonical name.
"""
from __future__ import annotations

import ast
import re
import warnings
from collections import Counter, defaultdict
from dataclasses import dataclass, field

warnings.filterwarnings("ignore", category=SyntaxWarning)

HEADER_MAX = 90
OPTIONAL_MARK = re.compile(r"(may contain|\+/-|\[\+/-\]|\(\+/-\)|peut contenir)\s*:?", re.I)
DESCRIPTOR = {  # parenthetical words that describe, not name, an ingredient
    "organic", "certified organic", "nano", "non-nano", "vegan", "natural", "naturally derived", "and", "or",
    "plant derived", "plant-derived", "sustainably sourced", "fair trade", "cold pressed", "ecocert", "cosmos",
    "vegetable", "synthetic", "biodegradable", "upcycled", "microbiome", "patented", "trace", "",
}
FRAGRANCE_HUB = {"fragrance", "parfum", "perfume", "fragrance/parfum"}


@dataclass
class ParsedList:
    header: str | None
    tokens: list[str] = field(default_factory=list)
    optional: list[bool] = field(default_factory=list)


def split_top(s: str, seps=",") -> list[str]:
    out, depth, cur = [], 0, []
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        if ch in seps and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


import html as _html


def clean(t: str) -> str:
    t = t.replace(" ", " ").strip()
    t = re.sub(r"[*†‡¹²³⁴]+", "", t)
    t = re.sub(r"\s+", " ", t).strip(" .;:-").lower()
    t = re.sub(r"^(ingredients|ingrédients|inci|active ingredients?|inactive ingredients?|purpose)\s*:?\s*", "", t)
    t = re.sub(r"\s+\d+(\.\d+)?\s*%$", "", t)            # concentration suffix, e.g. "avobenzone 2%"
    t = re.sub(r"\s*\b\d{2,7}-\d{2}-\d\b", "", t)          # CAS registry numbers
    t = re.sub(r"\s*<iln\d+>", "", t)                       # supplier codes
    t = re.sub(r"\\.*$", "", t) if "\\" in t else t        # backslash-separated translations: keep first
    t = _html.unescape(t).replace("•", " ")
    t = re.sub(r"\(f\.i\.l\.[^)]*\)", "", t)                # supplier formula references
    t = re.sub(r"^[\s\(\)\[\]:;,±+\-–]+(?=[a-z0-9])", "", t)  # leading "(+/-):" debris
    return re.sub(r"\s+", " ", t).strip(" .;:-[]")


ABBREV = {"st", "var", "ssp", "spp", "subsp", "no", "denat", "sd", "vit", "approx", "fl", "oz", "inc", "co"}


def split_periods(s: str) -> list[str]:
    """Split run-together entries joined by '. ' at bracket depth 0, but not after abbreviations (st., var., denat.)."""
    out, buf, depth = [], [], 0
    for i, ch in enumerate(s):
        depth += ch in "([{"; depth -= ch in ")]}"; depth = max(depth, 0)
        if ch == "." and depth == 0 and re.match(r"\s+[*†‡]*[a-z]", s[i + 1:], re.I):
            word = re.findall(r"[a-z]+$", "".join(buf).lower())
            if not (word and word[0] in ABBREV):
                out.append("".join(buf)); buf = []; continue
        buf.append(ch)
    out.append("".join(buf))
    return out


def parse_raw(raw) -> tuple[str, list[ParsedList]]:
    """Return (status, lists). status: missing | unparseable | single | multi."""
    if not isinstance(raw, str):
        return "missing", []
    try:
        parts = ast.literal_eval(raw)
    except Exception:
        return "unparseable", []
    lists: list[ParsedList] = []
    cur = ParsedList(header=None)
    for p in parts:
        s = p.strip()
        if s.endswith(":") and len(s) < HEADER_MAX and not OPTIONAL_MARK.search(s):
            if cur.tokens or cur.header:
                lists.append(cur)
            cur = ParsedList(header=s.rstrip(":").strip()); continue
        if s.startswith("-") or s.startswith("•"):
            continue  # marketing bullet, not an INCI list
        optional = False
        for seg_i, seg in enumerate(OPTIONAL_MARK.split(s)):
            if OPTIONAL_MARK.fullmatch(seg.strip() + (":" if not seg.strip().endswith(":") else "")) or seg.strip().lower() in ("may contain", "+/-"):
                optional = True; continue
            for tok in [x for piece in split_top(seg) for x in split_periods(piece)]:
                c = clean(tok)
                if 1 < len(c) <= 120:
                    cur.tokens.append(c); cur.optional.append(optional)
    if cur.tokens or cur.header:
        lists.append(cur)
    lists = [l for l in lists if l.tokens]
    if not lists:
        return "unparseable", []
    return ("multi" if len(lists) >= 2 else "single"), lists


def alternatives(token: str) -> list[str]:
    """Names a single token offers for the same ingredient (synonyms, translations, colour index numbers)."""
    names: list[str] = []
    m = re.fullmatch(r"(.+?)\s*\(([^()]+)\)\s*", token)
    if m:
        outer, inner = m.group(1).strip(), m.group(2).strip()
        names.append(outer)
        if inner not in DESCRIPTOR and len(inner) >= 3:
            names += [x.strip() for x in re.split(r"[/,\\]", inner) if x.strip() and x.strip() not in DESCRIPTOR]
    elif "(" not in token and re.search(r"[/\\]", token):
        names += [x.strip() for x in re.split(r"\s*[/\\]\s*", token) if x.strip()]
    else:
        names.append(token)
    names = [re.sub(r"\s+", " ", n).strip(" .") for n in names]
    if len(names) > 1:
        outs = []
        for n in names:  # expand slash alternatives inside the outer name too
            outs += [x.strip() for x in re.split(r"\s*/\s*", n)] if "/" in n and "(" not in n else [n]
        names = outs
    return [n for n in dict.fromkeys(names) if n]


LANG_GROUPS = {
    "water": {"water", "aqua", "eau", "agua", "aqua purificata", "purified water", "deionized water"},
    "fragrance": {"fragrance", "parfum", "perfume", "fragrance/parfum", "parfum/fragrance"},
    "flavor": {"flavor", "flavour", "aroma"},  # INCI "aroma" denotes flavour, not fragrance
    "mineral oil": {"mineral oil", "paraffinum liquidum", "huile minerale", "huile minérale"},
}
LANG_INDEX = {n: g for g, names in LANG_GROUPS.items() for n in names}
CI_RE = re.compile(r"\b(?:c\.?\s?[il1]\.?)\s*(\d{5})(?::\d)?\b")
NON_INGREDIENT = re.compile(r"^(shade|color|colour|formula)\s*#?\s*\d+|\b(supports|contains|helps|becomes|nourishes)\b|^and\b|^(oil|copolymer|alpha|coco|extract)$")
MALFORMED = re.compile(r"^[\(\)\[\]:;,±+\-–]|may also contain|^\d+$|^[^a-z]*$")


PART_WORDS = re.compile(r"\b(root|leaf|leaves|extract|oil|seed|flower|fruit|water|butter|wax|bark|peel|stem|kernel|juice|ferment|powder|resin|wood|gum)\b")


def compact(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name)


def classify(tok: str):
    """Deterministic mapping of one token: returns (key, method, confidence). No cross-token chaining."""
    if MALFORMED.search(tok):
        return None, "malformed", "none"
    if NON_INGREDIENT.search(tok) or len(tok.split()) > 10:
        return None, "non-ingredient-text", "none"
    parts = [p.strip() for p in re.split(r"\s*[/\\]\s*|\s*\(\s*|\s*\)\s*|\s*,\s*", tok) if p.strip()]
    if parts and all(p in LANG_INDEX for p in parts) and len({LANG_INDEX[p] for p in parts}) == 1:
        return LANG_INDEX[parts[0]], "language-synonym", "high"
    m = CI_RE.search(tok) or re.match(r"^(\d{5})\b(?=\s*(\(|/|$))", tok)
    if m and 10000 <= int(m.group(1)) <= 79999:
        return f"ci {m.group(1)}", "colour-index", "high"
    if re.match(r"^denat\b", tok):
        return "alcoholdenat", "abbreviation-repair", "medium"
    m = re.fullmatch(r"(.+?)\s*\(([^()]+)\)", tok)
    if m and PART_WORDS.search(m.group(2)):
        m = None  # parenthetical carries identity (plant part or form): keep whole name
    if m and m.group(1).strip() not in LANG_INDEX:
        outer = m.group(1).strip()
        if outer in LANG_INDEX:
            return LANG_INDEX[outer], "language-synonym", "high"
        return compact(outer), "trailing-gloss-dropped", "medium"
    if tok in LANG_INDEX:
        return LANG_INDEX[tok], "language-synonym", "high"
    return compact(tok), "exact-normalised", "high"


CI_COMMON_NAME: dict[str, str | None] = {}


def build_mapping(tokens: list[str]):
    """token -> (canonical, method, confidence, group size). Canonical = most frequent surface form sharing the key."""
    freq = Counter(tokens)
    keyed = {t: classify(t) for t in freq}
    groups = defaultdict(list)
    for t, (k, meth, conf) in keyed.items():
        if k is not None:
            groups[k].append(t)
    label = {}
    for k, members in groups.items():
        if k in LANG_GROUPS:
            label[k] = k
        elif k.startswith("ci "):
            label[k] = k.upper().replace("CI ", "CI ")
        else:
            plain = [m for m in members if keyed[m][1] == "exact-normalised"]
            if plain:
                label[k] = max(plain, key=lambda m: (freq[m], -len(m)))
            else:
                best = max(members, key=lambda m: (freq[m], -len(m)))
                label[k] = re.sub(r"\s*\([^()]*\)\s*$", "", best).strip() if keyed[best][1] == "trailing-gloss-dropped" else best
    # data-derived colour-index name dictionary: "titanium dioxide" -> ci 77891 when the name pairs with one CI number
    pair = defaultdict(Counter)
    for t, (k, meth, conf) in keyed.items():
        if meth == "colour-index":
            nm = re.sub(r"\(?\s*c\.?\s?[il1]\.?\s*\d{5}(:\d)?\s*\)?|/|\[.*?\]|\bnano\b", " ", t)
            nm = re.sub(r"[^a-z0-9 ]", " ", nm); nm = re.sub(r"\s+", " ", nm).strip()
            if len(nm) >= 3:
                pair[compact(nm)][k] += freq[t]
    ci_name = {}
    for nm, cnt in pair.items():
        k, n = cnt.most_common(1)[0]
        if n >= 3 and n / sum(cnt.values()) >= 0.9:
            ci_name[nm] = k
    for t, (k, meth, conf) in list(keyed.items()):
        if meth == "exact-normalised" and k in ci_name:
            keyed[t] = (ci_name[k], "ci-name-dictionary", "medium")
            groups[k].remove(t); groups[ci_name[k]].append(t)
    for k, members in groups.items():
        if k.startswith("ci "):
            names = Counter()
            for m_ in members:
                nm = re.sub(r"\(?\s*c\.?\s?[il1]\.?\s*\d{5}(:\d)?\s*\)?|[/\[\]]", " ", m_)
                nm = re.sub(r"\s+", " ", nm).strip(" ()")
                if nm and not re.search(r"\d{5}", nm):
                    names[nm] += freq[m_]
            label[k] = k.upper()
            CI_COMMON_NAME[label[k]] = names.most_common(1)[0][0] if names else None
    mapping = {}
    for t, (k, meth, conf) in keyed.items():
        if k is None:
            mapping[t] = (None, meth, conf, 0)
        else:
            mapping[t] = (label[k], meth, conf, len(groups[k]))
    return mapping, groups


def canonical_list(tok: str, mapping: dict) -> list[tuple[str, str, str]]:
    """All canonical ingredients a token stands for. Tokens naming several colour-index pigments expand to each."""
    cis = set(CI_RE.findall(tok))
    if cis or re.match(r"^\d{5}\b", tok) or re.search(r"iron oxide|ultramarine|\bci\b", tok):
        cis |= {n for n in re.findall(r"(?<![\d-])(\d{5})(?![\d%])", tok) if 10000 <= int(n) <= 79999}
    cis = sorted(cis)
    if len(cis) > 1 and mapping[tok][1] not in ("non-ingredient-text",):
        return [(f"CI {c}", "colour-index-multi", "high") for c in cis]
    c, meth, conf, _ = mapping[tok]
    return [] if c is None else [(c, meth, conf)]
