import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "official_kit")]
from evaluate import Tools
from submission_v5 import Agent


class StreamingPolicyTests(unittest.TestCase):
    def test_matched_prefix_and_counted_completion(self):
        prefix = "Strydo green Drift running shoes size 7 under 8000 confirm these requirements"
        answers = []
        for suffix in ("thank you", "thank you actually size 8"):
            tools = Tools()
            agent = Agent(tools)
            agent.start("same opaque id")
            for word in (prefix + " " + suffix).split():
                self.assertNotIn("commit", agent.observe(word))
            self.assertEqual(tools.searches, 0)
            answers.append(agent.finish())
            self.assertEqual(agent.finish(), answers[-1])
            self.assertEqual(tools.searches, 1)
        self.assertTrue(all(answers))
        self.assertNotEqual(*answers)

    def test_query_omits_disjunction(self):
        class RecordingTools(Tools):
            def search(self, query="", filters=None, k=10):
                self.filters = dict(filters)
                return super().search(query, filters, k)
        tools = RecordingTools()
        agent = Agent(tools)
        agent.start(None)
        for word in "navy blue running shoes size nine".split():
            agent.observe(word)
        self.assertGreater(len(agent.cons.accepted["colour"]), 1)
        agent.finish()
        self.assertNotIn("colour", tools.filters)
