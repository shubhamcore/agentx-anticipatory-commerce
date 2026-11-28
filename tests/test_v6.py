"""Regressions for late requirements and reversible counted retrieval."""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "official_kit")]
from evaluate import Tools
from submission_v6 import Agent


class V6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "official_kit/catalogue.csv").open(encoding="utf8") as stream:
            cls.products = {row["product_id"]: row for row in csv.DictReader(stream)}

    def resolve(self, text, *, prefetch=False):
        tools = Tools()
        agent = Agent(tools, prepare_early=prefetch)
        agent.start(None)
        for word in text.split():
            self.assertNotIn("commit", agent.observe(word))
        prepared = tools.searches
        result = agent.finish()
        return self.products.get(result), prepared, tools.searches

    def test_late_measured_size(self):
        row, _, searches = self.resolve(
            "Navy Strydo Cushion sandals under 1400. The size turns out to be 11."
        )
        self.assertEqual(row["size"], "11")
        self.assertIn("Cushion", row["title"])
        self.assertEqual(searches, 1)

    def test_exclusion_does_not_override_positive_model(self):
        row, _, _ = self.resolve("Urbanyx black jeans size 28 under 2600 Skinny model, excluding the Slim version")
        self.assertIn("Skinny", row["title"])

    def test_exclusion_only(self):
        row, _, _ = self.resolve("Strydo olive sandals below 1400 without the Strap model, size 10")
        self.assertIn("Cushion", row["title"])

    def test_reversible_preparation_reuses_rows_across_size_change(self):
        prefix = "Strydo green Drift running shoes size 7 under 8000 that is all"
        for suffix, size in [("", "7"), (" actually size 8", "8")]:
            row, prepared, searches = self.resolve(prefix + suffix, prefetch=True)
            self.assertEqual(row["size"], size)
            self.assertEqual((prepared, searches), (1, 1))

    def test_category_change_needs_new_counted_search(self):
        row, prepared, searches = self.resolve(
            "Tanaro navy shirt size XXL under 1000. Actually make that a kurta",
            prefetch=True,
        )
        self.assertEqual((prepared, searches), (1, 2))
        self.assertTrue(row is None or row["category"] == "kurtas")
