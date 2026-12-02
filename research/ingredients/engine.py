"""Ingredient entity resolution for Gloss Margin.

Raw strings are never modified; every mapping records method and confidence.
Engine version 1.4 (1.3 + redirects of rare variants to frequent names: qualifier strip, gloss key, slash synonyms,
broken-bracket repair, label prefixes; wider typo repair; "(and)" and ";" lists; product-name and short-code drops).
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


LOCANT_AFTER = re.compile(r"\d+(?:,\d+)*-")


def split_top(s: str, seps=",") -> list[str]:
    """Split on separators outside brackets. Engine 1.3: a comma between a digit and a locant run ending in '-'
    (e.g. '1,2-hexanediol', '3,3,5,5-tetramethyl') is part of a chemical name, not a separator."""
    out, depth, cur = [], 0, []
    for i, ch in enumerate(s):
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        if ch == "," and i > 0 and s[i - 1].isdigit() and LOCANT_AFTER.match(s, i + 1):
            cur.append(ch); continue
        if ch in seps and depth == 0:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


import html as _html


def clean(t: str) -> str:
    t = t.replace(" ", " ").strip()
    t = re.sub(r"[*†‡¹²³⁴]+|&d?dagger;?", "", t)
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
            pieces = [x for piece in split_top(seg) for x in split_periods(piece)]
            joined = []
            for x in pieces:  # '1, 2-hexanediol' written with a space: rejoin the lone locant
                if joined and re.fullmatch(r"\s*\d+\s*", joined[-1]) and re.match(r"\s*\d+(?:,\d+)*-", x):
                    joined[-1] = joined[-1].strip() + "," + x.strip()
                else:
                    joined.append(x)
            for tok in joined:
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
NON_INGREDIENT = re.compile(r"^shades?\s*:|\b(eyeshadow|lipstick|lip gloss|stick in)\b|^(shade|color|colour|formula)\s*#?\s*\d+|\b(supports|contains|helps|becomes|nourishes|soothes|protects?|hydrates|adds|smooth(?:s|es)|your|skin's|skin’s)\b|^and\b|^(oil|copolymer|alpha|coco|extract)$")
MALFORMED = re.compile(r"^[\(\)\[\]:;,±+\-–]|may also contain|^\d+$|^[^a-z]*$|^.{1,2}$")


PART_WORDS = re.compile(r"\b(root|leaf|leaves|extract|oil|seed|flower|fruit|water|butter|wax|bark|peel|stem|kernel|juice|ferment|powder|resin|wood|gum)\b")
GLOSS_PARTS = re.compile(r"\b(root|leaf|leaves|extract|oil|seed|flower|fruit|butter|wax|bark|peel|stem|kernel|juice|powder|resin|wood|gum|starch|cera)\b")
QUAL_LEAD = re.compile(r"^(sunscreen|all[- ]natural blend of|all[- ]natural|naturally derived)\s+")
QUAL_TAIL = re.compile(r"\s+(usp|nf|fcc|ph\.? ?eur|hydrator|naturally derived(?: compound)?|essential oil for fragrance|for fragrance)$")
TRANSLATION = re.compile(r"^(cera|cire|extrait|huile|beurre)\b|\bcera$")
EXTRA_PARTS = re.compile(r"\b(root|leaf|leaves|extract|oil|seed|flower|fruit|butter|wax|bark|peel|stem|kernel|juice|powder|resin|wood|gum|starch|sprout|germ|bran|needle|bud|husk|hull|shoot|berry|nut|cone|twig|tuber|rhizome|bulb|petal|sporocarp|callus|pulp|cell)s?\b")


def compact(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name)


def classify(tok: str):
    """Deterministic mapping of one token: returns (key, method, confidence). No cross-token chaining."""
    if MALFORMED.search(tok):
        return None, "malformed", "none"
    if NON_INGREDIENT.search(tok) or (len(tok.split()) > 10 and ":" in tok):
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
SPLITS: dict[str, list[str]] = {}     # engine 1.3: token -> parts when it is a concatenation of known names
TYPO: dict[str, str] = {}             # engine 1.3: rare token -> frequent token it repairs to
REDIRECT: dict[str, tuple[str, str]] = {}  # engine 1.4: rare token -> (frequent token, rule)


def gloss_key(t: str):
    """Key with parenthetical glosses removed, for binomial names with a plant part: 'zea mays (corn/ble) starch'
    and 'zea mays (corn) starch' share 'zeamaysstarch'. None when the name is not of that shape."""
    if "(" not in t and not re.match(r"^[a-z]+ [a-z]+ ", t):
        return None
    outer = re.split(r"\s*\(", t)[0].strip()
    if len(outer.split()) < 2:
        return None
    k = re.sub(r"\([^()]*\)", " ", t)
    inside = set(EXTRA_PARTS.findall(" ".join(re.findall(r"\(([^()]*)\)", t))))
    if inside - set(EXTRA_PARTS.findall(k)):
        return None  # '(rice bran)', '(pea sprout)': the gloss names a different part
    if "(" in k or ")" in k or not GLOSS_PARTS.search(k) or "/" in k:
        return None
    return compact(k)


def _glosses(t: str) -> set:
    return set(re.findall(r"[a-z]{3,}", " ".join(re.findall(r"\(([^()]*)\)", t))))


def _gloss_compatible(rare: str, target: str) -> bool:
    """A rare variant may join a target if either has no gloss or their glosses share a word:
    '(sunflower/tournesol)' joins '(sunflower)', but '(green tea)' does not join '(white tea)'."""
    g1, g2 = _glosses(rare), _glosses(target)
    return not g1 or not g2 or bool(g1 & g2 - {"tea", "oil", "extract", "organic"})


def _candidates(t: str):
    """Repairs a rare token could stand for, each with its rule name, most specific first."""
    out = []
    q = QUAL_TAIL.sub("", QUAL_LEAD.sub("", t)).strip()
    if q != t:
        out.append((q, "qualifier-stripped"))
    if ")" in t and ("(" not in t or t.index(")") < t.index("(")):
        out.append((re.sub(r"\s+", " ", t.replace(")", "", 1)).strip(), "broken-bracket"))
        out.append((t[t.index(")") + 1:].strip(), "broken-bracket"))
    if "[" in t and "]" not in t:
        out.append((t[:t.index("[")].strip(), "broken-bracket"))
    m = re.match(r"^([^:()/;]{1,40}):\s*(.+)$", t)
    if m and not re.search(r"\ballergens?$", m.group(1)):
        m = re.match(r"^[^:]+:\s*(.+)$", t)
        out.append((m.group(1).strip(), "label-prefix"))
    return out


def _segment(words, known, depth=0):
    """Split a word list into 2-3 consecutive known names (greedy, longest first)."""
    if depth > 2:
        return None
    for cut in range(len(words) - 1, 0, -1):
        left = " ".join(words[:cut])
        if left in known:
            rest = words[cut:]
            right = " ".join(rest)
            if right in known:
                return [left, right]
            sub = _segment(rest, known, depth + 1)
            if sub:
                return [left] + sub
    return None


def _edit1(a: str, b: str):
    """Position of a single edit turning a into b, or None."""
    if a == b or abs(len(a) - len(b)) > 1:
        return None
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        ok = a[i + 1:] == b[i + 1:] or (i + 1 < len(a) and a[i] == b[i + 1] and a[i + 1] == b[i] and a[i + 2:] == b[i + 2:])
    elif len(a) < len(b):
        ok = a[i:] == b[i + 1:]
    else:
        ok = a[i + 1:] == b[i:]
    return i if ok else None


def _prepare(freq: Counter) -> None:
    SPLITS.clear(); TYPO.clear(); REDIRECT.clear()
    known_strong = {t for t, n in freq.items() if n >= 20 and " and " not in t}
    known_and = {t for t, n in freq.items() if n >= 5}
    for t, n in freq.items():
        if n >= 5 or CI_RE.search(t):
            continue
        if " (and) " in t or ";" in t:  # engine 1.4: supplier '(and)' lists and ';'-joined entries
            raw = [re.sub(r"^[^:]{1,40}:\s*", "", x).strip(" ()") for x in re.split(r"\s*\(and\)\s*|\s*;\s*", t)]
            parts = [x for x in raw if x in known_and]
            if len(parts) >= 2:
                SPLITS[t] = parts
                continue
        if " and " in t:
            parts = [x.strip() for x in t.split(" and ")]
            if len(parts) == 2 and all(p in known_and for p in parts):
                SPLITS[t] = parts
                continue
        if "(" in t or "/" in t:
            continue
        seg = _segment(t.split(), known_strong)
        if seg and min(len(x) for x in seg) >= 4:  # 'arginine pca' is one INCI name, not two
            SPLITS[t] = seg
    common = [t for t, n in freq.items() if n >= 100 and len(t) >= 8 and not re.search(r"\d", t)]
    by_len = defaultdict(list)
    for c in common:
        by_len[len(c)].append(c)
    for t, n in freq.items():
        if n > 3 or len(t) < 8 or re.search(r"\d", t) or t in SPLITS:
            continue
        for L in (len(t) - 1, len(t), len(t) + 1):
            for c in by_len.get(L, []):
                pos = _edit1(t, c)
                # 1.3: 14+ letters, edit not in first/last 3. 1.4 adds: 8-13 letters if the target has 200+ uses;
                # 14+ letters may also be edited at the end. The first 3 letters are never edited (ethyl/methyl).
                if pos is None or pos < 3:
                    continue
                if len(t) == len(c) and pos >= len(c) - 3 and t[pos + 1:] == c[pos + 1:]:
                    continue  # substitution near the end changes a chemical suffix
                if (len(t) >= 14) or (freq[c] >= 200 and pos <= len(c) - 2):
                    TYPO[t] = c
                    break
            if t in TYPO:
                break
    # engine 1.4 redirects: a rare token (<5 uses) that is a variant of a frequent name (5+ uses, more uses than it)
    gk0 = defaultdict(Counter)
    for t, n in freq.items():
        k = gloss_key(t)
        if k and n >= 5:
            gk0[k][t] = n
    gk = {}
    for k, c in gk0.items():  # target: the gloss-free form if frequent, else the only frequent form; else ambiguous
        plain = [x for x in c if "(" not in x]
        if plain:
            gk[k] = Counter({max(plain, key=c.get): 1})
        elif len(c) == 1:
            gk[k] = c
    for t, n in freq.items():
        if n >= 5 or t in SPLITS or t in TYPO or CI_RE.search(t):
            continue
        target = None
        for cand, rule in _candidates(t):
            if classify(cand)[0] is None:
                continue
            if freq.get(cand, 0) >= 5:
                target = (cand, rule); break
            k = gloss_key(cand)
            if k and k in gk:
                target = (gk[k].most_common(1)[0][0], rule + "+gloss-key"); break
        if target is None:
            k = gloss_key(t)
            if k and k in gk and t not in gk[k] and _gloss_compatible(t, gk[k].most_common(1)[0][0]):
                target = (gk[k].most_common(1)[0][0], "gloss-key")
        if target is None and "/" in t:
            parts = [x.strip() for x in split_top(t, seps="/") if x.strip()]
            if len(parts) >= 2:
                hits = []
                ok = True
                for x in parts:
                    k = gloss_key(x)
                    if freq.get(x, 0) >= 5:
                        hits.append((freq[x], x))
                    elif k and k in gk:
                        hits.append((gk[k].most_common(1)[0][1], gk[k].most_common(1)[0][0]))
                    elif not TRANSLATION.search(x):
                        ok = False
                if ok and hits and len({h[1] for h in hits}) == 1:
                    target = (hits[0][1], "slash-synonym")
        if target and target[0] != t and freq.get(target[0], 0) > n:
            REDIRECT[t] = target


def build_mapping(tokens: list[str]):
    """token -> (canonical, method, confidence, group size). Canonical = most frequent surface form sharing the key."""
    freq = Counter(tokens)
    _prepare(freq)
    keyed = {t: classify(TYPO.get(t, REDIRECT.get(t, (t,))[0])) for t in freq}
    for t in TYPO:
        k, meth, conf = keyed[t]
        keyed[t] = (k, "typo-repair", "medium")
    for t, (_, rule) in REDIRECT.items():
        k, meth, conf = keyed[t]
        keyed[t] = (k, rule, "medium")
    moved = defaultdict(set)
    for t in REDIRECT:
        moved[classify(t)[0]].add(keyed[t][0])
    for t, (k, meth, conf) in list(keyed.items()):
        if t not in REDIRECT and t not in TYPO and len(moved.get(k, ())) == 1 and freq[t] < 5:
            keyed[t] = (next(iter(moved[k])), "follows-redirect", "medium")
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
    """All canonical ingredients a token stands for. Tokens naming several colour-index pigments expand to each;
    concatenations of known names (engine 1.3) expand to their parts."""
    if tok in SPLITS and all(p in mapping for p in SPLITS[tok]):
        out = []
        for p in SPLITS[tok]:
            out += [(c, "concatenation-split", "medium") for c, _, _ in canonical_list(p, mapping)]
        return out
    cis = set(CI_RE.findall(tok))
    if cis or re.match(r"^\d{5}\b", tok) or re.search(r"iron oxide|ultramarine|\bci\b", tok):
        cis |= {n for n in re.findall(r"(?<![\d-])(\d{5})(?![\d%])", tok) if 10000 <= int(n) <= 79999}
    cis = sorted(cis)
    if len(cis) > 1 and mapping[tok][1] not in ("non-ingredient-text",):
        return [(f"CI {c}", "colour-index-multi", "high") for c in cis]
    c, meth, conf, _ = mapping[tok]
    return [] if c is None else [(c, meth, conf)]
