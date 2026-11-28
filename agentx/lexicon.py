"""Lexicon — everything the parser knows about words.

Design decision (important for generalisation): the vocabulary is *derived
from the catalogue that is actually loaded*, then extended with a
language-level synonym layer. That means the agent adapts to the official
Rezolve catalogue automatically instead of hard-coding today's attribute
values. The synonym layer is generic retail / Hindi-English vocabulary, not
dataset answers.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .normalise import lemmatise_simple, normalise_token

# --- language-level synonym layer (term -> possible canonical values) --------
COLOUR_SYNONYMS: Dict[str, List[str]] = {
    "gray": ["grey", "gray"], "grey": ["grey", "gray"],
    "jetblack": ["black"], "jet": ["black"],
    "offwhite": ["off white", "white"], "cream": ["cream", "beige", "off white"],
    "charcoal": ["charcoal", "grey", "gray"], "anthracite": ["grey", "black"],
    "burgundy": ["burgundy", "maroon"], "wine": ["maroon", "burgundy"],
    "violet": ["violet", "purple"], "lavender": ["purple", "lavender"],
    "turquoise": ["teal", "turquoise"], "aqua": ["teal", "blue"],
    "metallic": ["silver", "metallic"], "golden": ["gold", "golden"],
    "tan": ["beige", "tan", "brown"], "coffee": ["coffee", "brown"],
    "rose": ["rose", "pink"], "sky": ["sky blue", "blue"],
    "royal": ["royal blue", "blue"], "multicolour": ["multicolour", "multi"],
    "multicolor": ["multicolour", "multi"],
    # Hindi-English
    "kaala": ["black"], "kala": ["black"], "kalu": ["black"],
    "safed": ["white"], "safaid": ["white"], "dhavla": ["white"],
    "neela": ["blue"], "nila": ["blue"], "laal": ["red"], "lal": ["red"],
    "hara": ["green"], "peela": ["yellow"], "pila": ["yellow"],
    "gulabi": ["pink"], "bhura": ["brown"], "kesari": ["orange"],
    "sunehra": ["gold"], "chandi": ["silver"],
    # multi-word colour phrases whose canonical form may differ
    # Multi-word colour phrases preserve alternatives. Specific modifiers such
    # as olive/navy are preferred when those values exist in the catalogue.
    "olive green": ["olive", "green"], "navy blue": ["navy", "blue"],
    "dark blue": ["navy", "blue"], "light blue": ["blue"],
    "baby blue": ["blue"], "bottle green": ["green"], "dark green": ["green"],
    "sea green": ["green"], "fluorescent green": ["green"],
    "dark grey": ["grey", "gray", "charcoal"], "dark gray": ["grey", "gray", "charcoal"],
    "light grey": ["grey", "gray"], "light gray": ["grey", "gray"],
    "charcoal grey": ["charcoal", "grey"], "charcoal gray": ["charcoal", "grey"],
    "baby pink": ["pink"], "hot pink": ["pink"], "maroon red": ["maroon"],
    "jet black": ["black"], "off white": ["white"], "royal blue": ["blue", "royal blue"],
    "sky blue": ["blue", "sky blue"],
    "tan brown": ["brown", "tan"],
}

CATEGORY_SYNONYMS: Dict[str, List[str]] = {
    "casual shoes": ["sneakers"], "casual sneakers": ["sneakers"],
    "running sneakers": ["running shoes"], "jogging shoes": ["running shoes"],
    "slides": ["sandals"], "floaters": ["sandals"],
    "hoodie": ["hoodies", "hoodie"], "hooded sweatshirt": ["hoodies", "hoodie"],
    "trackpants": ["track pants"], "trackpant": ["track pants"],
    "headset": ["headphones"], "wrist watch": ["watches", "watch"],
    "wristwatch": ["watches", "watch"], "wristwatches": ["watches", "watch"],
    "t shirts": ["t-shirt", "t-shirts"],
    "sneaker": ["sneakers", "sneaker"], "trainer": ["trainers", "sneakers"],
    "kicks": ["sneakers"], "runner": ["running shoes"], "runners": ["running shoes"],
    "footwear": ["__family_footwear__"], "shoe": ["shoes", "shoe"],
    "joota": ["shoes"], "joote": ["shoes"], "juta": ["shoes"], "jute": ["shoes"],
    "chappal": ["sandals", "flip flops"], "chappals": ["sandals", "flip flops"],
    "slipper": ["slippers", "flip flops"], "slippers": ["slippers", "flip flops"],
    "tshirt": ["t-shirt", "tshirt", "tee"], "tee": ["t-shirt", "tee"],
    "denim": ["jeans"], "pant": ["trousers", "pants"], "pants": ["trousers", "pants"],
    "chinos": ["trousers"], "trouser": ["trousers", "trouser"],
    "lower": ["trousers", "leggings"], "joggers": ["track pants", "trousers", "shorts"],
    "kurti": ["kurta", "kurti", "top"], "sari": ["saree"],
    "frock": ["dress"], "gown": ["dress"],
    "shades": ["sunglasses"], "sunnies": ["sunglasses"],
    "earbuds": ["earphones"], "tws": ["earphones"], "earbud": ["earphones"],
    "headphone": ["headphones"], "rucksack": ["backpack"], "bagpack": ["backpack"],
    "power bank": ["powerbank"], "cap": ["cap", "hat"], "hat": ["hat", "cap"],
    "apparel": ["__family_apparel__"], "clothing": ["__family_apparel__"],
    "clothes": ["__family_apparel__"], "kapde": ["__family_apparel__"],
    "accessories": ["__family_accessories__"],
    "electronics": ["__family_electronics__"], "gadgets": ["__family_electronics__"],
}

BRAND_NOISE = {"from", "by", "of", "brand", "ka", "ki", "se", "company", "make"}

# Generic head-nouns that should widen the category to a family (recall-safe).
FAMILY_HEADS: Dict[str, List[str]] = {
    "footwear": ["shoe", "sneaker", "sandal", "boot", "loafer", "flip flop", "heel"],
    "apparel": ["shirt", "jeans", "trouser", "kurta", "saree", "dress", "top",
                "hoodie", "jacket", "short", "legging", "tracksuit", "skirt",
                "sweater", "sweatshirt", "blazer"],
    "accessories": ["bag", "backpack", "wallet", "belt", "cap", "sock",
                    "sunglass", "watch", "scarf", "tie"],
    "electronics": ["headphone", "earphone", "speaker", "powerbank", "charger",
                    "tablet", "laptop", "camera", "bottle"],
}


class Lexicon:
    """Vocabulary derived from the loaded catalogue + generic synonyms."""

    def __init__(self, rows: List[dict]):
        self.rows = rows
        self.categories: Set[str] = set()
        self.colours: Set[str] = set()
        self.brands: Set[str] = set()
        self.sizes: Set[str] = set()
        self.sizes_by_category: Dict[str, Set[str]] = defaultdict(set)

        for r in rows:
            c = str(r.get("category", "")).strip().lower()
            if c:
                self.categories.add(c)
            col = str(r.get("colour", r.get("color", ""))).strip().lower()
            if col:
                self.colours.add(col)
            b = str(r.get("brand", "")).strip().lower()
            if b:
                self.brands.add(b)
            s = str(r.get("size", "")).strip()
            if s:
                self.sizes.add(s.lower())
                if c:
                    self.sizes_by_category[c].add(s.lower())

        # --- derived surface-form tables: surface -> {canonical values}
        self.cat_table: Dict[str, List[str]] = defaultdict(list)
        def _add(tbl, k, v):
            if v and v not in tbl[k]:
                tbl[k].append(v)
        for c in self.categories:
            _add(self.cat_table, c, c)
            _add(self.cat_table, lemmatise_simple(c), c)
            if c.endswith("ies"):
                _add(self.cat_table, c[:-1], c)
            _add(self.cat_table, c.replace("-", ""), c)
        for term, targets in CATEGORY_SYNONYMS.items():
            for t in targets:
                if t.startswith("__family_"):
                    fam = t.strip("_").replace("family_", "")
                    for c in self.categories:
                        if any(h in c for h in FAMILY_HEADS.get(fam, [])):
                            _add(self.cat_table, term, c)
                elif t in self.categories:
                    _add(self.cat_table, term, t)
                else:
                    # synonym whose canonical name is absent from this catalogue:
                    # fall back to a partial match against catalogue categories
                    for c in self.categories:
                        if lemmatise_simple(t) == lemmatise_simple(c) or t in c:
                            _add(self.cat_table, term, c)

        self.colour_table: Dict[str, List[str]] = defaultdict(list)
        for c in self.colours:
            _add(self.colour_table, c, c)
            _add(self.colour_table, c.replace(" ", ""), c)
        for term, targets in COLOUR_SYNONYMS.items():
            for t in targets:
                if t in self.colours:
                    _add(self.colour_table, term, t)
                else:
                    for c in self.colours:
                        if c.replace(" ", "") == t.replace(" ", ""):
                            _add(self.colour_table, term, c)

        self.brand_table: Dict[str, List[str]] = defaultdict(list)
        for b in self.brands:
            _add(self.brand_table, b, b)
            _add(self.brand_table, b.replace(" ", ""), b)
            _add(self.brand_table, b.replace("&", "and"), b)
            _add(self.brand_table, b.replace("&", ""), b)

        self.size_table: Dict[str, List[str]] = defaultdict(list)
        for s in self.sizes:
            _add(self.size_table, s, s)
        if "xxl" in self.sizes:
            _add(self.size_table, "2xl", "xxl")
            _add(self.size_table, "double xl", "xxl")
        # apparel word forms
        for word, canon in (("extra small", "xs"), ("small", "s"), ("medium", "m"),
                            ("large", "l"), ("extra large", "xl"),
                            ("double extra large", "xxl"), ("triple extra large", "xxxl")):
            if canon in self.sizes:
                _add(self.size_table, word, canon)
        for s in ("xs", "s", "m", "l", "xl", "xxl", "xxxl"):
            if s in self.sizes:
                _add(self.size_table, s, s)

        # vocab lists for prefix / fuzzy matching
        self.colour_vocab = sorted(self.colour_table.keys())
        self.brand_vocab = sorted(self.brand_table.keys())
        self.cat_vocab = sorted(self.cat_table.keys())
        self.size_vocab = sorted(self.size_table.keys())

        self.max_cat_n = max([len(k.split()) for k in self.cat_table] + [1])
        self.max_colour_n = max([len(k.split()) for k in self.colour_table] + [1])
        self.max_brand_n = max([len(k.split()) for k in self.brand_table] + [1])
        self.max_size_n = max([len(k.split()) for k in self.size_table] + [1])

    # ------------------------------------------------------------------ helpers
    def categories_of_sizes(self, size_token: str) -> Set[str]:
        out = set()
        for c, szs in self.sizes_by_category.items():
            if size_token in szs:
                out.add(c)
        return out

    def is_apparel_size(self, size_token: str) -> bool:
        s = size_token.lower()
        if s in ("xs", "s", "m", "l", "xl", "xxl", "xxxl"):
            return True
        return any(
            s in szs and not s.isdigit() and s != "one size"
            for szs in self.sizes_by_category.values()
        )

    def __repr__(self) -> str:
        return (f"Lexicon(cats={len(self.categories)}, colours={len(self.colours)}, "
                f"brands={len(self.brands)}, sizes={len(self.sizes)})")
