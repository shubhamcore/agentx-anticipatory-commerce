"""Incremental request parser.

The parser is *stateless and idempotent*: given the words seen so far it
re-derives the whole parse. That is a deliberate choice:
  * no state-drift bugs from patching state token by token,
  * corrections are trivially consistent (later token re-derives everything),
  * the same function powers the offline harness, the tests and the live demo.

Two design goals guide constraint construction (language coverage is finite):

  INV-1 (recall): every *plausible* reading of the prefix is kept. When a token
        is ambiguous ("black" ... "white" with no correction cue) the slot
        keeps BOTH values as an OR-set instead of guessing one. A wrong guess
        is what causes wrong commits; an extra value only costs a little
        earliness.

  INV-2 (precision on exclusion): a value is *removed* from the store only when
        there is explicit, trustworthy evidence - a correction cue ("no wait",
        "actually", "make it") or an explicit negation ("not", "without").
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .lexicon import BRAND_NOISE, Lexicon
from .normalise import (is_prefix_of, lemmatise_simple, normalise_token,
                        parse_number_phrase, parse_number_token, fuzzy_candidates)

# --------------------------------------------------------------------- cues ---
CORRECTION_CUES_MULTI = [
    ("no", "wait"), ("no", "no"), ("i", "mean"), ("make", "it"),
    ("on", "second", "thought"), ("change", "it", "to"), ("i", "said"),
    ("sorry", "i", "meant"), ("rather", "than"), ("scratch", "that"),
    ("let", "me", "correct"), ("correction",), ("galat", "hai"),
    ("make", "that"), ("change", "that", "to"), ("i", "meant"),
    ("switch", "to"), ("change", "to"), ("replace", "with"),
    ("hold", "on"),
    ("on", "second", "thoughts"), ("to", "be", "clear"),
]
CORRECTION_CUES_SINGLE = {
    "actually", "instead", "correction", "wait", "sorry", "rather",
    "arre", "arey", "oops", "oops-", "typo", "matlab", "correction:",
}
NEGATION_CUES_MULTI = [("other", "than"), ("apart", "from"), ("except", "for"),
                       ("anything", "but"), ("any", "colour", "but"),
                       ("any", "color", "but"), ("not", "in")]
NEGATION_CUES_SINGLE = {"not", "no", "except", "without", "excluding", "nahi",
                        "chhod", "chhodo", "alawa", "sivay", "bina"}
BUDGET_CUES_SINGLE = {
    "under", "below", "beneath", "less", "upto", "up", "within", "max",
    "maximum", "budget", "price", "cost", "around", "approx", "approximately",
    "between", "rs", "rs.", "inr", "rupees", "rupee", "rupaye", "₹", "bucks",
    "cheaper", "spend", "se", "tak", "andar", "kam",
}
BUDGET_SOFT_CUES = {"around", "approx", "approximately", "about", "roughly",
                    "near", "lagbhag"}
SIZE_CUES = {"size", "sizes", "uk", "us", "eu", "no", "number", "numbar", "naap", "waist"}
SOFT_CUES = {"preferably", "prefer", "ideally", "maybe", "perhaps", "if",
             "possible", "like", "want", "would", "some", "any", "something"}
STOPWORDS = {
    "be", "been", "being", "am", "is", "are", "was", "were", "has", "have",
    "had", "do", "does", "did", "will", "would", "could", "should", "may",
    "might", "must", "we", "us", "our", "your", "its", "at", "on", "but",
    "so", "as", "than", "then", "these", "those", "there", "here", "very",
    "much", "more", "most", "less", "least", "give", "show", "search", "look",
    "buy", "get", "take", "let", "make", "put", "see", "try", "ask", "tell",
    "a", "an", "the", "me", "my", "i", "want", "need", "looking", "for", "find",
    "show", "please", "can", "you", "would", "like", "to", "buy", "get", "some",
    "something", "good", "best", "and", "or", "with", "in", "of", "is", "are",
    "it", "that", "this", "which", "have", "has", "do", "does", "mujhe",
    "chahiye", "kuch", "ek", "hai", "ka", "ki", "ke", "bhi", "please,",
    "thanks", "thank", "asap", "today", "available", "quickly", "pair",
    "pairs", "one", "just", "only", "also", "for",
}

NUM_TOKEN_RE = re.compile(r"^[₹]?\d[\d,]*(\.\d+)?(k|thousand|hazaar|hazar|hajaar|lakh)?$", re.I)
RANGE_TOKEN_RE = re.compile(r"^[₹]?(\d[\d,]*)\s*(?:-|to|–|—)\s*[₹]?(\d[\d,]*)(k)?$", re.I)


# ---------------------------------------------------------------- dataclasses
@dataclass
class Mention:
    slot: str                      # category | colour | size | brand | price_max | price_min | price_soft
    values: Set[str] = field(default_factory=set)
    numeric: Optional[float] = None
    confidence: float = 0.0
    start: int = 0
    end: int = 0
    surface: str = ""
    kind: str = "hard"             # hard | soft | neg
    weight: float = 1.0
    preference: List[str] = field(default_factory=list)   # synonym preference order
    generation: int = 0
    superseded: bool = False
    provisional: bool = False

    def key(self) -> Tuple[str, str]:
        return (self.slot, self.surface)


@dataclass
class SlotState:
    slot: str
    accepted: Set[str] = field(default_factory=set)     # OR-set (recall-safe)
    rejected: Set[str] = field(default_factory=set)
    numeric: Optional[float] = None                     # for price_max / price_min
    price_soft: Optional[float] = None
    primary: Optional[str] = None                      # preferred reading of a synonym
    confidence: float = 0.0
    status: str = "ABSENT"
    evidence: List[str] = field(default_factory=list)
    position: int = -1
    history: List[Dict] = field(default_factory=list)

    @property
    def ambiguous(self) -> bool:
        return len(self.accepted) > 1

    def as_dict(self) -> Dict:
        return {
            "slot": self.slot, "accepted": sorted(self.accepted),
            "rejected": sorted(self.rejected), "numeric": self.numeric,
            "confidence": round(self.confidence, 4), "status": self.status,
            "position": self.position, "evidence": self.evidence,
            "ambiguous": self.ambiguous, "primary": self.primary,
        }


@dataclass
class ParseResult:
    words: List[str]
    position: int                       # number of words seen
    slots: Dict[str, SlotState]
    mentions: List[Mention] = field(default_factory=list)
    correction_cues: List[int] = field(default_factory=list)
    correction_events: List[Dict] = field(default_factory=list)
    pending_negation: bool = False
    last_token_complete: bool = True
    provisional: List[Mention] = field(default_factory=list)
    unknown_tokens: List[str] = field(default_factory=list)

    # convenience -------------------------------------------------------
    @property
    def hard_slots(self) -> Dict[str, SlotState]:
        return {k: v for k, v in self.slots.items()
                if v.status in ("CONFIRMED", "AMBIGUOUS", "CORRECTED")}

    @property
    def since_last_value(self) -> int:
        """j = number of words since the last confidently stated filter value.
        A correction is announced locally, so j is the strongest single signal
        that no correction is still coming."""
        ends = [m.end for m in self.mentions
                if m.kind == "hard" and not m.provisional and not m.superseded
                and (m.values or m.numeric is not None)]
        if not ends:
            return self.position
        return max(0, (self.position - 1) - max(ends))

    def accepted_map(self) -> Dict[str, Set[str]]:
        return {k: set(v.accepted) for k, v in self.slots.items() if v.accepted}

    def rejected_map(self) -> Dict[str, Set[str]]:
        return {k: set(v.rejected) for k, v in self.slots.items() if v.rejected}

    def price_bounds(self) -> Tuple[Optional[float], Optional[float]]:
        lo = self.slots.get("price_min")
        hi = self.slots.get("price_max")
        return (lo.numeric if lo and lo.numeric is not None else None,
                hi.numeric if hi and hi.numeric is not None else None)

    def as_dict(self) -> Dict:
        return {
            "position": self.position,
            "slots": {k: v.as_dict() for k, v in self.slots.items()},
            "correction_cues": self.correction_cues,
            "correction_events": self.correction_events,
            "last_token_complete": self.last_token_complete,
            "provisional": [m.key() for m in self.provisional],
            "unknown_tokens": self.unknown_tokens,
        }


# -------------------------------------------------------------------- parser
class IncrementalParser:
    def __init__(self, lexicon: Lexicon, conf_hard: float = 0.75):
        self.lex = lexicon
        self.conf_hard = conf_hard

    # -- public -------------------------------------------------------------
    def parse(self, words: Sequence[str]) -> ParseResult:
        self._pending_extra = None
        self._number_stops = {i for i, w in enumerate(words) if w.rstrip().endswith((',', '.', ';'))}
        words = [normalise_token(w) for w in words]
        n = len(words)
        mentions: List[Mention] = []
        cues: List[int] = []
        consumed: Set[int] = set()
        i = 0
        pending_negation_until = -1

        while i < n:
            w = words[i]
            if not w:
                i += 1
                continue

            # 1. correction cues (multi-word first so "no wait" never becomes negation)
            hit = self._match_multi(words, i, CORRECTION_CUES_MULTI)
            if hit is not None:
                cues.append(i)
                i += hit
                continue
            if w in CORRECTION_CUES_SINGLE and not (w == "wait" and i == 0):
                cues.append(i)
                i += 1
                continue

            # Price phrases such as "not more than" are not negated colours.
            m, adv = self._try_budget(words, i)
            if m is not None:
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue
            # Hindi "navy, nahi, olive" explicitly replaces a stated colour.
            if w == "nahi" and mentions and i > 0:
                cues.append(i)
                i += 1
                continue
            # 2. negation cues
            hit = self._match_multi(words, i, NEGATION_CUES_MULTI)
            if hit is not None:
                pending_negation_until = i + hit + 2
                i += hit
                continue
            if w in NEGATION_CUES_SINGLE:
                pending_negation_until = i + 2
                i += 1
                continue

            negated = i < pending_negation_until

            # 3. budget expressions (forward and backward hinglish forms)
            m, adv = self._try_budget(words, i)
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue
            m = self._try_budget_backward(words, i)
            if m is not None:
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i += 1
                continue

            # 4. explicit size cue + value
            m, adv = self._try_size_cued(words, i)
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue

            # 5. brands (longest n-gram wins)
            m, adv = self._try_table(words, i, "brand")
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue

            # 6. categories
            m, adv = self._try_table(words, i, "category")
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue

            # 7. colours
            m, adv = self._try_table(words, i, "colour")
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue

            # 7b. postfix size form: "<size> size"  (e.g. "xl size", "9 size")
            m, adv = self._try_size_postfix(words, i)
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue

            # 8. bare apparel size letters (xl, xxl ...) - only when unambiguous
            m, adv = self._try_bare_size(words, i, mentions)
            if m is not None:
                m.kind = "neg" if negated else m.kind
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
                i = max(i + 1, adv)
                continue

            # 9. bare numbers -> soft, ambiguous reading (never hard)
            m, adv = self._try_bare_number(words, i, mentions)
            if m is not None:
                mentions.append(m)
                consumed.update(range(m.start, m.end + 1))
            i = max(i + 1, adv)

        # ---- provisional look-ahead on the final (possibly partial) token ----
        provisional: List[Mention] = []
        last_complete = True
        if n >= 1:
            provisional, last_complete = self._provisional(words, n - 1, consumed)

        slots, events = self._resolve(mentions, cues, n)
        unknown = [w for k, w in enumerate(words)
                   if k not in consumed and w not in STOPWORDS and not w.isdigit()]

        return ParseResult(
            words=list(words), position=n, slots=slots, mentions=mentions,
            correction_cues=cues, correction_events=events,
            pending_negation=pending_negation_until >= n,
            last_token_complete=last_complete, provisional=provisional,
            unknown_tokens=unknown,
        )

    # ------------------------------------------------------------- matching
    def _match_multi(self, words: List[str], i: int,
                     patterns: Sequence[Sequence[str]]) -> Optional[int]:
        for pat in sorted(patterns, key=len, reverse=True):
            L = len(pat)
            if i + L <= len(words) and all(words[i + k] == pat[k] for k in range(L)):
                return L
        return None

    def _lookup(self, text: str, table: str) -> Optional[List[str]]:
        t = text.strip().lower()
        tbl = {"brand": self.lex.brand_table, "category": self.lex.cat_table,
               "colour": self.lex.colour_table, "size": self.lex.size_table}[table]
        if t in tbl:
            return list(tbl[t])
        # "jacket S" is a category followed by a size, not plural "jackets".
        if ' ' in t and t.split()[-1] in ('s', 'm', 'l', 'xl', 'xs', 'xxl'):
            return None
        compact = t.replace(" ", "")
        if compact in tbl:
            return list(tbl[compact])
        variants = [lemmatise_simple(compact)]
        if compact.endswith("ies"):
            variants.append(compact[:-1])        # hoodies -> hoodie
            variants.append(compact[:-3] + "y")  # parties -> party
        if compact.endswith("es"):
            variants.append(compact[:-1])        # watches -> watche
            variants.append(compact[:-2])        # watches -> watch
        if compact.endswith("s"):
            variants.append(compact[:-1])        # shirts -> shirt
        for v in variants:
            if v in tbl:
                return list(tbl[v])
        return None

    def _try_table(self, words: List[str], i: int, table: str):
        max_n = {"brand": self.lex.max_brand_n, "category": self.lex.max_cat_n,
                 "colour": self.lex.max_colour_n, "size": self.lex.max_size_n}[table]
        for L in range(min(max_n, len(words) - i), 0, -1):
            if any(not words[i + k] for k in range(L)):
                continue
            text = " ".join(words[i:i + L])
            vals = self._lookup(text, table)
            fuzzy = False
            if (not vals and text not in STOPWORDS and len(text) >= (4 if table == 'colour' else 5)
                    and not (L > 1 and words[i+L-1] in self.lex.sizes)):
                canonical = {'brand':self.lex.brands, 'category':self.lex.categories,
                             'colour':self.lex.colours, 'size':self.lex.sizes}[table]
                possibilities = fuzzy_candidates(text, canonical,
                                                  max_dist=1, min_len=4)
                possible_values = {key for key,_ in possibilities}
                if len(possible_values) == 1:
                    vals = list(possible_values)
                    fuzzy = True
            if not vals:
                continue
            if table == "size" and len(text) <= 1:
                continue
            pref = list(vals)
            vals = set(vals)
            weight = 1.0 if text in (self.lex.brands if table == "brand" else
                                     self.lex.categories if table == "category" else
                                     self.lex.colours if table == "colour" else
                                     self.lex.sizes) else 0.93
            if L > 1 and weight == 1.0:
                weight = 0.98        # multi-word exact is still exact
            conf = weight
            if fuzzy:
                conf = weight = 0.8
            m = Mention(slot=table, values=vals, confidence=conf, start=i,
                        end=i + L - 1, surface=text, weight=weight, preference=pref)
            return m, i + L
        return None, i + 1

    # --------------------------------------------------------------- budget
    def _try_budget(self, words: List[str], i: int):
        w = words[i]
        phrase_len = self._match_multi(words, i, [("not", "more", "than"), ("no", "more", "than"),
                                                   ("at", "most"), ("at", "least"), ("no", "less", "than"),
                                                   ("not", "under"), ("not", "below")])
        lower_bound = (w in ('above', 'over', 'minimum') or
                       words[i:i+2] in (['at','least'],['not','under'],['not','below']) or words[i:i+3] == ['no','less','than'])
        is_cue = w in BUDGET_CUES_SINGLE or phrase_len is not None or lower_bound
        soft = w in BUDGET_SOFT_CUES
        if not is_cue:
            return None, i + 1
        if w in ("up",) and not (i + 1 < len(words) and words[i + 1] in ("to", "till")):
            return None, i + 1
        if w == "less" and not (i + 1 < len(words) and words[i + 1] == "than"):
            return None, i + 1
        j = i + (phrase_len or 1)
        while j < len(words) and words[j] in ('is','of','at','a','the','budget', '=', ':'):
            j += 1
        if j < len(words) and words[j] in ("to", "till", "than"):
            j += 1
        if j < len(words) and words[j] in ("rs", "rs.", "inr", "₹"):
            j += 1
        # "between 1000 and 2000"
        if w == "between":
            num1, adv1 = self._read_number(words, j)
            if num1 is None:
                return None, i + 1
            k = adv1
            if k < len(words) and words[k] in ("and", "to", "-", "se"):
                k += 1
            num2, adv2 = self._read_number(words, k)
            if num2 is None:
                return None, i + 1
            lo, hi = min(num1, num2), max(num1, num2)
            m = Mention(slot="price_max", numeric=float(hi), confidence=0.97,
                        start=i, end=adv2 - 1, surface=" ".join(words[i:adv2]), weight=1.0)
            m2 = Mention(slot="price_min", numeric=float(lo), confidence=0.97,
                         start=i, end=adv2 - 1, surface=m.surface, weight=1.0)
            self._pending_extra = [m2]
            return m, adv2
        num, adv = self._read_number(words, j)
        if num is None:
            return None, i + 1
        conf = 0.80 if soft else 0.97
        slot = "price_soft" if soft else "price_min" if lower_bound else "price_max"
        m = Mention(slot=slot, numeric=float(num) * (1.25 if soft else 1.0),
                    confidence=conf, start=i, end=adv - 1,
                    surface=" ".join(words[i:adv]), weight=1.0, kind="soft" if soft else "hard")
        return m, adv

    def _try_budget_backward(self, words: List[str], i: int):
        """Hinglish postfix budgets: '2000 se kam', '2000 tak', '2000 ke andar'."""
        w = words[i]
        if w not in ("se", "tak", "andar", "kam", "ceiling", "limit"):
            return None
        # need a number right before
        num, _ = self._read_number_rev(words, i - 1)
        if num is None:
            return None
        if w == "se" and not (i + 1 < len(words) and words[i + 1] in ("kam", "neeche", "niche", "andar")):
            return None
        start = i - 1
        return Mention(slot="price_max", numeric=float(num), confidence=0.93,
                       start=start, end=i, surface=" ".join(words[start:i + 1]), weight=0.95)

    def _read_number(self, words: List[str], j: int) -> Tuple[Optional[float], int]:
        """Read a number phrase starting at j; returns (value, next_index)."""
        if j >= len(words):
            return None, j
        tok = words[j]
        mr = RANGE_TOKEN_RE.match(tok)
        if mr:
            lo = parse_number_token(mr.group(1))
            hi = parse_number_token(mr.group(2) + (mr.group(3) or ""))
            if lo is not None and hi is not None:
                return float(max(lo, hi)), j + 1
        # multi token attempts: longest first
        for L in range(min(8, len(words) - j), 0, -1):
            if j + L <= len(words):
                if any(pos in self._number_stops for pos in range(j, j + L - 1)):
                    continue
                if L > 1 and words[j][0:1].isdigit() and words[j + 1] not in (
                        'hundred', 'thousand', 'hazaar', 'hazar', 'hajaar', 'lakh', 'k', 'sau'):
                    continue
                val = parse_number_phrase(words[j:j + L])
                if val is not None and val >= 0:
                    # avoid swallowing arbitrary words
                    if L == 1 or all(parse_number_token(x) is not None or
                                     x.lower() in ("hundred", "thousand", "hazaar",
                                                   "hazar", "hajaar", "lakh", "k", "sau", "saadhe")
                                     for x in words[j:j + L]):
                        return val, j + L
        return None, j

    def _read_number_rev(self, words: List[str], j: int) -> Tuple[Optional[float], int]:
        if j < 0:
            return None, j
        if words[j] == 'ke':
            j -= 1
        if words[j] in ('rupee','rupees','rs','inr'):
            j -= 1
        for start in range(max(0, j - 7), j + 1):
            val, adv = self._read_number(words, start)
            if val is not None and adv == j + 1:
                return val, start - 1
        return None, j

    # ----------------------------------------------------------------- size
    def _try_size_cued(self, words: List[str], i: int):
        w = words[i]
        if w not in SIZE_CUES:
            return None, i + 1
        j = i + 1
        while j < len(words) and words[j] in ('is','of','a','the','equals','equal','to'):
            j += 1
        if j >= len(words):
            return None, i + 1
        # 'size number nine' style filler
        if words[j] == "number" and j + 1 < len(words):
            j += 1
        num, adv = self._read_number(words, j)
        if num is not None and 1 <= num <= 60:
            val = str(int(num)) if float(num).is_integer() else str(num)
            vals = {val}
            if val not in self.lex.sizes:
                # tolerate catalogue format variants (UK 9 / 9.0 / EU 42)
                cands = {s for s in self.lex.sizes
                         if re.sub(r"[^\d]", "", s) == re.sub(r"[^\d]", "", val) and s}
                if cands:
                    vals = cands
            return Mention(slot="size", values=vals, confidence=0.96, start=i,
                           end=adv - 1, surface=" ".join(words[i:adv]), weight=1.0), adv
        for length in range(min(self.lex.max_size_n, len(words) - j), 0, -1):
            vals = self._lookup(" ".join(words[j:j + length]), "size")
            if vals:
                return Mention(slot="size", values=set(vals), confidence=0.95, start=i,
                               end=j + length - 1, surface=" ".join(words[i:j + length]), weight=0.98), j + length
        return None, i + 1

    def _try_size_postfix(self, words: List[str], i: int):
        """Indian-English word order: 'xl size', 'nine size', '9 size'."""
        if i + 1 >= len(words) or words[i + 1] not in ("size", "sizes", "waist", "number", "numbar"):
            return None, i + 1
        w = words[i]
        vals: Set[str] = set()
        num = parse_number_token(w)
        if num is not None and 1 <= num <= 60 and float(num).is_integer():
            v = str(int(num))
            vals = {v} if v in self.lex.sizes else {
                s for s in self.lex.sizes
                if re.sub(r"[^\d]", "", s) == re.sub(r"[^\d]", "", v) and s}
        if not vals:
            looked = self._lookup(w, "size")
            if looked:
                vals = set(looked)
        if not vals:
            return None, i + 1
        return Mention(slot="size", values=vals, confidence=0.94, start=i,
                       end=i + 1, surface=" ".join(words[i:i + 2]), weight=0.97), i + 2

    def _try_bare_size(self, words: List[str], i: int, mentions: List[Mention]):
        w = words[i]
        # Apparel size words and abbreviations are explicit values, including
        # corrections before the category arrives. Never infer bare shoe numbers.
        for length in range(min(self.lex.max_size_n, len(words) - i), 0, -1):
            surface = " ".join(words[i:i + length])
            vals = self.lex.size_table.get(surface)
            if vals and not surface.isdigit() and surface not in ("one", "us", "eu"):
                return Mention(slot="size", values=set(vals), confidence=0.90,
                               start=i, end=i + length - 1, surface=surface,
                               weight=0.9), i + length
        if w not in self.lex.size_table:
            return None, i + 1
        if len(w) <= 2 and not self.lex.is_apparel_size(w):
            return None, i + 1
        # only if apparel context already established, else too risky
        cat_known = any(m.slot == "category" for m in mentions)
        if not cat_known:
            return None, i + 1
        if w in ("one", "s", "m", "l", "no", "us", "eu", "sizes"):
            if w not in ("xl", "xxl", "xxxl"):
                return None, i + 1
        vals = set(self.lex.size_table[w])
        return Mention(slot="size", values=vals, confidence=0.88, start=i, end=i,
                       surface=w, weight=0.9, kind="soft"), i + 1

    def _try_bare_number(self, words: List[str], i: int, mentions: List[Mention]):
        w = words[i]
        # longest number phrase first: "2 thousand", "do hazaar", "twenty five"
        num, adv = self._read_number(words, i)
        adv = max(adv, i + 1)
        if num is None:
            return None, i + 1
        if w.startswith('₹'):
            return Mention(slot='price_max',numeric=float(num),confidence=.97,
                           start=i,end=adv-1,surface=' '.join(words[i:adv])),adv
        # Elliptical correction: "size eight, actually six" inherits size.
        prior_size = [m for m in mentions if m.slot == 'size']
        if prior_size and str(int(num)) in self.lex.sizes and float(num).is_integer():
            prior_end = prior_size[-1].end
            if any(w in CORRECTION_CUES_SINGLE or w == 'meant' for w in words[prior_end + 1:i]):
                return Mention(slot='size', values={str(int(num))}, confidence=0.93,
                               start=i, end=adv-1, surface=' '.join(words[i:adv])), adv
        if any(m.slot in ("price_max", "size") and m.start <= i <= m.end for m in mentions):
            return None, i + 1
        cat_vals: Set[str] = set()
        for m in mentions:
            if m.slot == "category":
                cat_vals |= m.values
        plausible_size = False
        if 2 <= num <= 15:
            for c in cat_vals:
                if str(int(num)) in self.lex.sizes_by_category.get(c, set()):
                    plausible_size = True
        if plausible_size:
            return Mention(slot="size", values={str(int(num))}, confidence=0.62,
                           start=i, end=i, surface=w, weight=0.6, kind="soft"), adv
        if num >= 100:
            return Mention(slot="price_max", numeric=float(num), confidence=0.55,
                           start=i, end=max(i, adv - 1),
                           surface=" ".join(words[i:adv]), weight=0.55,
                           kind="soft"), adv
        return None, adv

    # ---------------------------------------------------------- provisional
    def _provisional(self, words: List[str], last: int, consumed: Set[int]):
        """Predict from a partially typed final token (the 'partial request'
        requirement). Returns (mentions, last_token_complete)."""
        if last in consumed or not words[last]:
            return [], True
        tok = words[last]
        if NUM_TOKEN_RE.match(tok) or parse_number_token(tok) is not None:
            # a digit may still be extended ("2" -> "2000"): never a hard fact
            return [], False
        if len(tok) < 3 or tok in STOPWORDS:
            return [], True
        out: List[Mention] = []
        for table, vocab, slot in (("category", self.lex.cat_vocab, "category"),
                                   ("colour", self.lex.colour_vocab, "colour"),
                                   ("brand", self.lex.brand_vocab, "brand")):
            hits = is_prefix_of(tok, vocab, min_len=3)
            if not hits:
                continue
            vals: Set[str] = set()
            for h in hits:
                tbl = {"category": self.lex.cat_table, "colour": self.lex.colour_table,
                       "brand": self.lex.brand_table}[table]
                vals |= set(tbl.get(h, set()))
            if not vals:
                continue
            # confidence falls with the number of competing completions
            conf = min(0.72, 0.25 + 0.11 * len(tok)) / max(1, len(vals) ** 0.5)
            out.append(Mention(slot=slot, values=vals, confidence=conf, start=last,
                               end=last, surface=tok, weight=conf, kind="soft",
                               provisional=True))
        return out, not bool(out)

    # -------------------------------------------------------------- resolve
    def _resolve(self, mentions: List[Mention], cues: List[int], n: int):
        slots: Dict[str, SlotState] = {}
        events: List[Dict] = []
        for slot in ("category", "colour", "size", "brand", "price_max", "price_min", "price_soft"):
            ms = sorted([m for m in mentions if m.slot == slot], key=lambda m: m.start)
            if not ms:
                continue
            # generation: bump when a correction cue sits before a later mention
            gen = 0
            prev_end = -1
            for m in ms:
                if any(prev_end < c < m.start for c in cues):
                    gen += 1
                m.generation = gen
                prev_end = m.end
            live = [m for m in ms if m.generation == gen]
            dead = [m for m in ms if m.generation != gen]
            for d in dead:
                d.superseded = True

            st = SlotState(slot=slot)
            hard_live = [m for m in live if m.kind in ("hard",) and not m.provisional]
            soft_live = [m for m in live if m.kind == "soft"]
            neg_live = [m for m in live if m.kind == "neg"]

            for m in live:
                if m.kind == "neg":
                    st.rejected |= m.values
                elif m.kind == "hard":
                    st.accepted |= m.values
            if slot in ("price_max", "price_min", "price_soft"):
                nums = [m.numeric for m in (hard_live or live) if m.numeric is not None]
                if nums:
                    # recall-safe aggregation: loosest bound wins
                    st.numeric = min(nums) if slot == "price_max" else max(nums)
            if slot not in ("price_max", "price_min", "price_soft"):
                st.accepted -= st.rejected
                for m in live:
                    if m.kind != "hard":
                        continue
                    for cand in (m.preference or sorted(m.values)):
                        if cand in st.accepted:
                            st.primary = cand
                            break
                    if st.primary:
                        break
            st.confidence = max([m.confidence for m in live] or [0.0])
            st.position = max(m.end for m in live)
            st.evidence = [f"[{m.start}-{m.end}] '{m.surface}' -> "
                           f"{sorted(m.values) if m.values else m.numeric} "
                           f"({m.kind}{', provisional' if m.provisional else ''})"
                           for m in live]

            if not hard_live and soft_live:
                st.status = "PROVISIONAL"
                st.values_soft = True  # type: ignore[attr-defined]
                if not st.accepted:
                    st.accepted = set().union(*[m.values for m in soft_live]) if any(m.values for m in soft_live) else set()
                    st.confidence = min(st.confidence, 0.7)
            elif st.accepted and len(st.accepted) > 1:
                st.status = "AMBIGUOUS"
            elif st.accepted or st.numeric is not None:
                st.status = "CORRECTED" if gen > 0 else "CONFIRMED"
            elif st.rejected:
                st.status = "CONFIRMED"     # pure negation slot
            else:
                st.status = "PROVISIONAL"

            st.history = [
                {"surface": m.surface, "values": sorted(m.values), "numeric": m.numeric,
                 "kind": m.kind, "conf": round(m.confidence, 3), "span": [m.start, m.end],
                 "superseded": m.superseded}
                for m in ms
            ]
            slots[slot] = st

            for d in dead:
                events.append({
                    "type": "correction", "slot": slot, "obsolete": sorted(d.values) or d.numeric,
                    "obsolete_span": [d.start, d.end],
                    "replacement": sorted(st.accepted) or st.numeric,
                    "cue_index": next((c for c in cues if d.end < c <= st.position), None),
                })

        # attach any extra mention produced by range parsing
        extra = getattr(self, "_pending_extra", None)
        if extra:
            for m in extra:
                st = slots.get(m.slot)
                if st is None:
                    slots[m.slot] = SlotState(slot=m.slot, accepted=set(), numeric=m.numeric,
                                              confidence=m.confidence, status="CONFIRMED",
                                              position=m.end, evidence=[m.surface])
                elif st.numeric is None:
                    st.numeric = m.numeric
            self._pending_extra = None
        return slots, events
