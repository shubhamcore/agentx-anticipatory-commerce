"""Competition entry with late requirement handling and reversible preparation."""
import re

from agentx.models import tokens
from agentx.parser import IncrementalParser
from submission_v5 import Agent as V5Agent


class LateSizeParser(IncrementalParser):
    """Accept a measured size introduced by a short clause before the value."""

    def parse(self, words):
        text = " ".join(words)
        text = re.sub(
            r"\b(size|waist|uk)\s+(?:now|turns out to be|i measured(?: is)?)\s*:?\s*"
            r"(?=[\w])",
            r"\1 ",
            text,
        )
        return super().parse(text.split())


MODEL_NEGATORS = {"not", "exclude", "excluding", "without", "avoid", "except", "than", "but"}


class Agent(V5Agent):
    """Only finish() can release. Optional prefetch prepares a reversible result."""

    def __init__(self, tools, *, prepare_early=False):
        super().__init__(tools)
        self.parser = LateSizeParser(self.parser.lex, self.parser.conf_hard)
        self.prepare_early = prepare_early

    def _parse(self):
        filters = super()._parse()
        self.excluded_models = set()
        if MODEL_NEGATORS.isdisjoint(self.parsed.words):
            return filters
        # Explicit exclusions can occur after a positive model requirement.
        # Restrict model matching to the active category just as V5 does.
        words = tokens(" ".join(self.parsed.words))
        categories = self.cons.accepted.get("category", ())
        phrases = self.model_vocabulary.by_category
        available = set().union(*(phrases.get(c, ()) for c in categories)) if categories else self.model_vocabulary.phrases
        # When a category correction has occurred, ignore earlier model terms.
        corrections = [
            event["cue_index"] for event in self.parsed.correction_events
            if event["slot"] == "category" and event.get("cue_index") is not None
            and not set(event.get("obsolete", ())) <= set(categories)
        ]
        if corrections:
            words = tokens(" ".join(self.parsed.words[max(corrections) + 1:]))
        positives = []
        for index, word in enumerate(words):
            for phrase in available:
                if phrase[0] != word or words[index:index + len(phrase)] != phrase:
                    continue
                before = list(words[max(0, index - 4):index])
                while before and before[-1] in {"the", "a", "an", "model", "style", "version"}:
                    before.pop()
                if before and (
                    before[-1] in {"not", "exclude", "excluding", "without", "avoid", "except"}
                    or before[-2:] in (["anything", "but"], ["other", "than"])
                ):
                    self.excluded_models.add(phrase)
                else:
                    positives.append((index, len(phrase), phrase))
        if self.excluded_models:
            self.model_phrase = max(positives)[2] if positives else None
        return filters

    def observe(self, word):
        result = super().observe(word)
        if self.prepare_early and self.max_searches > 1 and not self.cache:
            categories = self.cons.accepted.get("category", ())
            state = self.parsed.slots.get("category")
            if len(categories) == 1 and state and state.confidence >= .9:
                self._retrieve({"category": next(iter(categories))})
                self.trace[-1].update(reason="counted_category_prefetch", searches=self.searches)
        return result

    def _retrieve(self, filters):
        rows = super()._retrieve(filters)
        return [
            row for row in rows
            if not any(self.model_vocabulary.matches(row, phrase) for phrase in self.excluded_models)
        ]
