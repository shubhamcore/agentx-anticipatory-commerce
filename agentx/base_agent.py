"""Official AgentX interface. Only counted tools.search retrieves products.

No development requests, targets, IDs, or gold filters are read by this module.
Catalogue access during construction builds language vocabulary only.
"""
from pathlib import Path
import os

from agentx.adapter import load_catalogue
from agentx.lexicon import Lexicon
from agentx.parser import IncrementalParser, BUDGET_CUES_SINGLE, SIZE_CUES, BRAND_NOISE
from agentx.candidates import Matcher, constraints_from_parse
from agentx.language import normalize_observations


class AdaptiveAgent:
    def __init__(self, tools):
        self.tools = tools
        path = Path(os.environ.get('AGENTX_CATALOGUE', Path(__file__).resolve().parents[1] / 'official_kit' / 'catalogue.csv'))
        vocabulary_rows = load_catalogue(str(path))
        self.result_limit = len(vocabulary_rows) + 1
        self.parser = IncrementalParser(Lexicon(vocabulary_rows))
        # No product index retained: only vocabularies derived above are used.
        self.parser.lex.rows = []
        del vocabulary_rows
        self.matcher = Matcher([])
        self.max_searches = int(os.environ.get('AGENTX_SEARCH_BUDGET', '3'))
        if self.max_searches < 1:
            raise ValueError('AGENTX_SEARCH_BUDGET must be at least 1')
        self.enable_early = os.environ.get('AGENTX_EARLY', '1') == '1'
        self.settle_words = int(os.environ.get('AGENTX_SETTLE_WORDS', '1'))
        if self.settle_words < 0:
            raise ValueError('AGENTX_SETTLE_WORDS must be nonnegative')
        self.start(None)

    def start(self, request_id):
        self.words = []
        self.cache = {}
        self.searches = 0
        self.current = None
        self.trace = []
        self.candidate_count = None

    def _parse(self):
        self.parsed = self.parser.parse(normalize_observations(self.words))
        self.cons = constraints_from_parse(self.parsed)
        filters = {k: sorted(v)[0] for k, v in self.cons.accepted.items() if len(v) == 1}
        for k, v in self.cons.primary.items():
            filters[k] = v
        if self.cons.price_max is not None:
            filters['max_price'] = int(self.cons.price_max) if self.cons.price_max.is_integer() else self.cons.price_max
        if self.cons.price_min is not None:
            filters['min_price'] = self.cons.price_min
        return filters

    def _retrieve(self, filters):
        key = tuple(sorted(filters.items()))
        # Re-filter only results of a counted search that covered this query.
        # A correction that widens/replaces a cached filter requires a new call.
        for cached_key, rows in self.cache.items():
            covered = True
            for field, value in cached_key:
                now = filters.get(field)
                if now is None or (field == 'max_price' and now > value) or (
                    field == 'min_price' and now < value) or (
                    field not in ('min_price', 'max_price') and now != value):
                    covered = False
                    break
            if covered:
                return [p for p in rows if self.matcher.matches(p, self.cons)]
        if key not in self.cache:
            if self.searches >= self.max_searches:
                return []
            raw = self.tools.search(query='', filters=filters, k=self.result_limit)
            self.searches += 1
            self.cache[key] = [dict(p, id=str(p.get('product_id', p.get('id')))) for p in raw]
        return self.cache[key]

    def observe(self, word):
        self.words.append(word)
        filters = self._parse()
        confidence = min((st.confidence for st in self.parsed.slots.values()), default=0.0)
        out = {'filters': filters, 'confidence': confidence}
        # Category/colour/size evidence + a settling interval. Future
        # corrections remain unknowable; this is a risk policy, not a proof.
        required = {'category', 'colour'}
        cats = self.cons.accepted.get('category', set())
        if any(self.parser.lex.sizes_by_category.get(c) for c in cats):
            required.add('size')
        pending = self.parsed.pending_negation or any(
            c >= len(self.words) - 3 for c in self.parsed.correction_cues)
        tail = self.parsed.words[len(self.words) - self.parsed.since_last_value:]
        pending = pending or bool(set(tail) & ({
            'no', 'nahi', 'sorry', 'actually', 'wait', 'change', 'correction',
            'meant', 'instead', 'rather', 'oops', 'matlab', 'make', 'size', 'uk', 'i', 'only',
            'waist', 'under', 'budget', 'max', 'below', 'within', 'from', 'brand'}
            | BUDGET_CUES_SINGLE | SIZE_CUES | BRAND_NOISE))
        eligible = (self.enable_early and self.current is None
                    and required <= set(filters)
                    and self.parsed.since_last_value >= self.settle_words
                    and self.parsed.last_token_complete and not pending
                    and confidence >= 0.9 and self.searches < self.max_searches - 1)
        if eligible:
            hits = self._retrieve(filters)
            hits = [p for p in hits if self.matcher.matches(p, self.cons)]
            self.candidate_count = len(hits)
            if len(hits) == 1:
                self.current = hits[0]['id']
                out['commit'] = self.current
                out['confidence'] = min(confidence, 0.99)
        # Commit policy is deliberately conservative; finish always re-parses.
        self.trace.append({'word': word, **out, 'searches': self.searches,
                           'settled_words': self.parsed.since_last_value,
                           'candidate_count': self.candidate_count,
                           'gates': {'required_slots': required <= set(filters),
                                     'token_complete': self.parsed.last_token_complete,
                                     'cue_resolved': not pending,
                                     'settled': self.parsed.since_last_value >= self.settle_words,
                                     'confidence': confidence >= 0.9,
                                     'early_budget': self.searches < self.max_searches - 1}})
        return out

    def finish(self):
        filters = self._parse()
        hits = self._retrieve(filters)
        hits = [p for p in hits if self.matcher.matches(p, self.cons)]
        ranked = self.matcher.rank(hits, self.cons)
        return str(ranked[0]['id']) if ranked else None


class Agent(AdaptiveAgent):
    """Default: reversible preparation, irreversible answer only at stream end.

    No observe() return in safe mode contains a `commit` key. Therefore an
    arbitrary suffix cannot turn an earlier display into a wrong commit.
    This structural guarantee concerns early displays, not final accuracy.
    """
    def __init__(self, tools):
        self.policy = os.environ.get('AGENTX_POLICY', 'safe')
        if self.policy in ('conservative','heuristic','confirmed'): self.policy = 'safe'
        if self.policy not in ('safe', 'adaptive', 'finish_only'):
            raise ValueError('AGENTX_POLICY must be safe, adaptive, or finish_only')
        super().__init__(tools)

    def start(self, request_id):
        super().start(request_id)
        self.prefetched = False
        self.proposal = None
        self.final_answer = None
        self.finished = False

    def observe(self, word):
        if self.finished:
            raise RuntimeError('Call start() before observing a new request after finish()')
        if self.policy == 'adaptive':
            return super().observe(word)
        self.words.append(word)
        filters = self._parse()
        confidence = min((s.confidence for s in self.parsed.slots.values()), default=0.0)
        cats = self.cons.accepted.get('category', set())
        # One broad, counted category search pre-warms size/brand/colour changes.
        # Any replacement category can still use the reserved completion call.
        if (self.policy == 'safe' and self.enable_early and not self.prefetched
                and len(cats) == 1 and self.parsed.slots['category'].confidence >= .9
                and self.max_searches >= 2):
            self._retrieve({'category': next(iter(cats))})
            self.prefetched = True
        hits = []
        covered = False
        for key, rows in self.cache.items():
            if all(filters.get(k) == v for k, v in key):
                covered = True
                hits = [p for p in rows if self.matcher.matches(p, self.cons)]
                break
        self.candidate_count = len(hits) if covered else None
        new_proposal = hits[0]['id'] if len(hits) == 1 and confidence >= .9 else None
        old_proposal = self.proposal
        self.proposal = new_proposal
        event = ('PROPOSE' if old_proposal is None and new_proposal else
                 'REVISE' if old_proposal and new_proposal and old_proposal != new_proposal else
                 'WITHDRAW' if old_proposal and not new_proposal else 'WAIT')
        out = {'filters': filters, 'confidence': confidence}
        self.trace.append({'word': word, **out, 'searches': self.searches,
                           'candidate_count': self.candidate_count,
                           'proposal': new_proposal, 'event': event,
                           'release_state': 'SPECULATIVE_ONLY',
                           'settled_words': self.parsed.since_last_value,
                           'gates': {'category_known': bool(cats),
                                     'cache_covers_query': covered,
                                     'unique_candidate': len(hits) == 1,
                                     'lexical_confidence': confidence >= .9,
                                     'stream_complete': False}})
        return out

    def finish(self):
        if not self.finished:
            self.final_answer = super().finish()
            self.finished = True
        return self.final_answer
