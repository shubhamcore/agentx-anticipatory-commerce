"""Candidate matching + ranking over the catalogue.

Matching semantics (documented, and mirrored by the offline harness):
    category  : product.category  in accepted['category']     (OR-set)
    colour    : product.colour    in accepted['colour']
    size      : product.size      in accepted['size']         (numeric-tolerant)
    brand     : product.brand     in accepted['brand']
    price     : price_min <= price <= price_max   (when present)
    rejected  : product must NOT match any rejected value
Everything absent = unconstrained.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .parser import ParseResult

NUM_RE = re.compile(r"\d+")


def _norm_size(s: str) -> str:
    s = str(s).strip().lower()
    digits = re.findall(r'\d+(?:\.\d+)?', s)
    if len(digits) == 1:
        return format(float(digits[0]), '.12g')
    return s


@dataclass
class Constraints:
    accepted: Dict[str, Set[str]] = field(default_factory=dict)
    rejected: Dict[str, Set[str]] = field(default_factory=dict)
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    price_soft: Optional[float] = None
    primary: Dict[str, str] = field(default_factory=dict)   # preferred synonym reading

    def is_empty(self) -> bool:
        return not self.accepted and not self.rejected and self.price_max is None \
            and self.price_min is None

    def n_hard(self) -> int:
        n = len([v for v in self.accepted.values() if v])
        n += len([v for v in self.rejected.values() if v])
        n += 1 if self.price_max is not None else 0
        n += 1 if self.price_min is not None else 0
        return n

    def key(self) -> str:
        parts = []
        for slot in sorted(self.accepted):
            parts.append(f"{slot}={'|'.join(sorted(self.accepted[slot]))}")
        for slot in sorted(self.rejected):
            parts.append(f"!{slot}={'|'.join(sorted(self.rejected[slot]))}")
        if self.price_min is not None:
            parts.append(f"pmin={self.price_min:.12g}")
        if self.price_max is not None:
            parts.append(f"pmax={self.price_max:.12g}")
        return "&".join(parts) if parts else "<empty>"

    def as_dict(self) -> Dict:
        return {
            "accepted": {k: sorted(v) for k, v in self.accepted.items()},
            "rejected": {k: sorted(v) for k, v in self.rejected.items()},
            "price_min": self.price_min,
            "price_max": self.price_max,
            "primary": self.primary,
        }

    def human(self) -> str:
        bits = []
        for slot in ("category", "brand", "colour", "size"):
            if slot in self.accepted and self.accepted[slot]:
                bits.append("/".join(sorted(self.accepted[slot])))
        if self.price_max is not None:
            bits.append(f"<= ₹{int(self.price_max)}")
        if self.price_min is not None:
            bits.append(f">= ₹{int(self.price_min)}")
        for slot in sorted(self.rejected):
            if self.rejected[slot]:
                bits.append("not " + "/".join(sorted(self.rejected[slot])))
        return " ".join(bits)


def constraints_from_parse(pr: ParseResult, include_soft: bool = False,
                           include_provisional: bool = False) -> Constraints:
    """Build the constraint store from a parse.

    Recall-safe rule: any slot whose status is CONFIRMED/AMBIGUOUS/CORRECTED
    contributes its whole OR-set. PROVISIONAL slots are only included when the
    caller asks (used for speculative pre-warming, never for commitment).
    """
    c = Constraints()
    for slot, st in pr.slots.items():
        usable_status = ("CONFIRMED", "AMBIGUOUS", "CORRECTED")
        if st.status not in usable_status and not (include_provisional and st.status == "PROVISIONAL"):
            continue
        if slot in ("price_max", "price_min"):
            if st.numeric is None:
                continue
            if st.status == "PROVISIONAL" and not include_provisional:
                continue
            if slot == "price_max":
                c.price_max = st.numeric if c.price_max is None else max(c.price_max, st.numeric)
            else:
                c.price_min = st.numeric if c.price_min is None else min(c.price_min, st.numeric)
            continue
        if slot == "price_soft":
            c.price_soft = st.numeric
            continue
        if st.accepted:
            c.accepted[slot] = set(st.accepted)
            if st.primary and len(st.accepted) > 1:
                c.primary[slot] = st.primary
        if st.rejected:
            c.rejected[slot] = set(st.rejected)
    if include_soft:
        for m in pr.provisional:
            if m.slot in ("price_max", "price_min"):
                continue
            if m.values:
                c.accepted.setdefault(m.slot, set()).update(m.values)
    return c


class Matcher:
    def __init__(self, rows: Sequence[dict]):
        self.rows = list(rows)
        self.by_id = {str(r["id"]): r for r in self.rows}

    def matches(self, r: dict, c: Constraints) -> bool:
        for slot, vals in c.accepted.items():
            if not vals:
                continue
            if slot == "size":
                got = _norm_size(r.get("size", ""))
                if not any(_norm_size(v) == got for v in vals):
                    return False
            else:
                got = str(r.get(slot, "")).strip().lower()
                if got not in {str(v).strip().lower() for v in vals}:
                    return False
        for slot, vals in c.rejected.items():
            if not vals:
                continue
            got = str(r.get(slot, "")).strip().lower()
            if slot == "size":
                got = _norm_size(got)
                if any(_norm_size(v) == got for v in vals):
                    return False
            elif got in {str(v).strip().lower() for v in vals}:
                return False
        price = float(r.get("price", 0))
        if c.price_max is not None and price > c.price_max:
            return False
        if c.price_min is not None and price < c.price_min:
            return False
        return True

    def select(self, c: Constraints, limit: Optional[int] = None) -> List[dict]:
        out = [r for r in self.rows if self.matches(r, c)]
        if limit is not None:
            out = out[:limit]
        return out

    # ------------------------------------------------------------------ rank
    @staticmethod
    def rank(cands: Sequence[dict], c: Constraints) -> List[dict]:
        """Deterministic, lexicographic ranking.

        Tier order matters: when a synonym is genuinely ambiguous ("tan" ->
        beige|brown) the language prior (c.primary) must win, *not* price
        headroom - a cheaper wrong colour is still wrong.
        """
        def key(r):
            prim = 0
            for slot, pref in c.primary.items():
                if str(r.get(slot, "")).strip().lower() == str(pref).strip().lower():
                    prim += 1
            cat_hit = 1 if ("category" in c.accepted and
                            str(r.get("category")) in c.accepted["category"]) else 0
            headroom = 0.0
            if c.price_max:
                headroom = 1.0 - min(1.0, float(r.get("price", 0)) / max(1.0, c.price_max))
            rid = int(re.sub(r"\D", "", str(r.get("id", "0"))) or 0)
            return (-prim, -cat_hit, -round(headroom, 6), rid, str(r.get('id','')))

        return sorted(cands, key=key)
