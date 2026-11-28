"""Official streaming entry point with explicit correction and range handling."""
import re

from agentx.normalise import lemmatise_simple

from submission_v6 import Agent as V6Agent, LateSizeParser


class RequestParser(LateSizeParser):
    """Resolve explicit revisions without widening genuine category conflicts."""

    def __init__(self, lexicon, confidence, model_phrases):
        super().__init__(lexicon, confidence)
        self.model_phrases = model_phrases

    def parse(self, words):
        text = " ".join(words)
        text = re.sub(
            r"\bno[,;]?\s+(?:i (?:have )?decided on|go back to|retain|use)\b",
            "actually", text,
        )
        text = re.sub(r"\b(\w+) is better than (\w+)\b", r"not \2 actually \1", text)
        text = re.sub(r"\b(?:priced|price|cost)\s+(?:from|between)\b", "between", text)
        text = re.sub(r"(?<!not )(?<!no )\bmore than\b", "above", text)
        self.active_category = None
        return super().parse(text.split())

    def _try_table(self, words, i, table):
        mention, advance = super()._try_table(words, i, table)
        if mention is None:
            return mention, advance
        if table == "colour" and mention.surface in {"read", "back"}:
            if not self._lookup(mention.surface, table):
                return None, i + 1
        if table == "category":
            phrase = tuple(words[i:advance])
            if phrase in self.model_phrases.get(self.active_category, ()):
                # A bare alias can also be a title model of the named category.
                # A later explicit category noun still reaches the normal parser.
                return None, i + 1
            if len(mention.values) == 1:
                self.active_category = next(iter(mention.values))
        return mention, advance


class Agent(V6Agent):
    """Observe-only parsing for the official stream; display requires completion."""

    def __init__(self, tools, *, prepare_early=False):
        super().__init__(tools, prepare_early=prepare_early)
        for category, phrases in self.model_vocabulary.by_category.items():
            category_words = {lemmatise_simple(word) for word in category.split()}
            short_names = {
                phrase[:-1] for phrase in phrases
                if len(phrase) > 1 and (
                    lemmatise_simple(phrase[-1]) in category_words
                    or category in self.parser.lex.cat_table.get(phrase[-1], ())
                )
            }
            phrases.update(short_names)
            self.model_vocabulary.phrases.update(short_names)
        self.parser = RequestParser(
            self.parser.lex, self.parser.conf_hard, self.model_vocabulary.by_category
        )
