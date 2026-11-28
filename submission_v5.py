"""Competition entry point. Release the answer once the stream closes."""
from submission_agent import Agent as V4Agent


class Agent(V4Agent):
    """Use the V4 safe completion policy and retrieve against final constraints."""

    def __init__(self, tools):
        super().__init__(tools)
        self.commit_mode = "finish_only"
        self.policy = "finish_only"

    def observe(self, word):
        if self.finished:
            raise RuntimeError("Start a new request before observing another word")
        self.words.append(word)
        filters = self._parse()
        confidence = min((slot.confidence for slot in self.parsed.slots.values()), default=0.0)
        self.trace.append({"word": word, "filters": filters, "action": "WAIT",
                           "reason": "awaiting_complete_requirements", "searches": self.searches})
        return {"filters": filters, "confidence": confidence}

    def _retrieve(self, filters):
        # Official exact filters cannot express a disjunction. Send only hard
        # singleton filters and bounds, then rank aliases on counted rows.
        query = {key: value for key, value in filters.items()
                 if len(self.cons.accepted.get(key, ())) <= 1}
        return super()._retrieve(query)
