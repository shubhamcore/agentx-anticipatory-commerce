"""Text normalisation utilities: number words, currency/budget expressions,
prefix matching, fuzzy distance. Pure stdlib, deterministic."""
from __future__ import annotations

import re
from typing import Iterable, List, Optional, Tuple

# ---------------------------------------------------------------- number words
UNIT_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90,
}
# Hindi / Hinglish numerals (code-mixed requests)
HINDI_NUMS = {
    "ek": 1, "do": 2, "teen": 3, "tin": 3, "char": 4, "chaar": 4, "panch": 5,
    "paanch": 5, "chhe": 6, "chhah": 6, "che": 6, "saat": 7, "sat": 7,
    "aath": 8, "ath": 8, "nau": 9, "no": None, "das": 10, "dus": 10,
    "gyarah": 11, "barah": 12, "barha": 12, "terah": 13,
    "chaudah": 14, "pandrah": 15, "solah": 16, "satrah": 17,
    "atharah": 18, "unnis": 19, "bees": 20, "dhai": 2.5,
}
MULT_WORDS = {
    "hundred": 100, "thousand": 1000, "hazaar": 1000, "hazar": 1000,
    "hajaar": 1000, "k": 1000, "lakh": 100000, "million": 1000000,
    "sau": 100,
}
CURRENCY_TOKENS = {"rs", "rs.", "inr", "rupees", "rupee", "rupaye", "rupaiya",
                   "₹", "/-", "only", "bucks", "paisa", "paise"}

_DIGIT_RE = re.compile(r"^\d+(?:[.,]\d+)?$")


def parse_number_token(tok: str) -> Optional[float]:
    """Parse a single token into a number: '1500', '1,500', '2k', '2.5k',
    'two', 'nau', '1500/-'. Returns None if not numeric."""
    t = tok.strip().lower().replace(",", "").replace("/-", "").lstrip("₹")
    if not t:
        return None
    t = t.rstrip(".")
    if t in UNIT_WORDS:
        return float(UNIT_WORDS[t])
    if t in HINDI_NUMS and HINDI_NUMS[t] is not None:
        return float(HINDI_NUMS[t])
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(k|thousand|hazaar|hazar|hajaar|lakh)?", t)
    if m:
        val = float(m.group(1))
        mult = m.group(2)
        if mult:
            val *= MULT_WORDS[mult]
        return val
    return None


def parse_number_phrase(tokens: List[str]) -> Optional[float]:
    """Parse multi-token numbers: ['two','thousand'], ['do','hazaar'],
    ['one','thousand','five','hundred']."""
    if not tokens:
        return None
    # single token fast path
    if len(tokens) == 1:
        return parse_number_token(tokens[0])
    total = 0.0
    current = 0.0
    consumed = False
    for tok in tokens:
        if tok.lower() == 'saadhe':
            consumed = True
            current += 0.5
            continue
        n = parse_number_token(tok)
        if n is None:
            if tok.lower() in MULT_WORDS:
                n = float(MULT_WORDS[tok.lower()])
            else:
                break
        low = tok.strip().lower()
        if low in MULT_WORDS:
            if n == 100:
                current = (current or 1.0) * n
            else:
                total += (current or 1.0) * n
                current = 0.0
        else:
            current += n
        consumed = True
    if not consumed:
        return None
    total += current
    return total if total > 0 else None


def normalise_token(tok: str) -> str:
    """Lowercase, strip punctuation that never matters (keep & and - and digits)."""
    t = tok.strip().lower()
    t = t.replace("’", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"^[^\w&₹+-]+|[^\w&₹+-]+$", "", t)
    return t


def lemmatise_simple(word: str) -> str:
    """Very small morphological reducer for catalogue matching (plural -> base)."""
    w = word
    if len(w) > 3:
        if w.endswith("ies"):
            return w[:-3] + "y"
        if w.endswith("es") and w[:-2].endswith(("sh", "ch", "ss", "x")):
            return w[:-2]
        if w.endswith("s") and not w.endswith(("ss", "us", "is")):
            return w[:-1]
    return w


def levenshtein(a: str, b: str, cap: int = 3) -> int:
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        best = i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
            best = min(best, cur[-1])
        if best > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def fuzzy_candidates(tok: str, vocab: Iterable[str], max_dist: int = 1,
                     min_len: int = 5) -> List[Tuple[str, int]]:
    """Return [(vocab_entry, distance)] for near-miss spellings."""
    if len(tok) < min_len:
        return []
    out = []
    for v in vocab:
        if abs(len(v) - len(tok)) > max_dist:
            continue
        d = levenshtein(tok, v, cap=max_dist)
        if d <= max_dist:
            out.append((v, d))
    return out


def is_prefix_of(tok: str, vocab: Iterable[str], min_len: int = 2) -> List[str]:
    """Which vocab entries does `tok` prefix? Used for partial-word prediction."""
    if len(tok) < min_len:
        return []
    return [v for v in vocab if v != tok and v.startswith(tok)]


def shingles_join(words: List[str], n: int, sep: str = " ") -> List[Tuple[str, int]]:
    """All n-grams as (joined_string, start_index)."""
    out = []
    for i in range(len(words) - n + 1):
        out.append((sep.join(words[i:i + n]), i))
    return out
