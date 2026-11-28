"""Regression checks for V7 correction semantics and the release boundary."""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "official_kit")]
from evaluate import Tools
from submission_v7 import Agent


class V7Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "official_kit/catalogue.csv").open(encoding="utf8") as source:
            cls.products = {row["product_id"]: row for row in csv.DictReader(source)}

    def resolve(self, text, *, prepare_early=False):
        tools = Tools()
        agent = Agent(tools, prepare_early=prepare_early)
        agent.start(None)
        for word in text.split():
            self.assertNotIn("commit", agent.observe(word))
        answer = agent.finish()
        return self.products.get(answer), tools.searches

    def test_repeated_revision_replaces_colour(self):
        product, count = self.resolve(
            "Pacevo red running shoes size 8 budget 4000 wait black no I decided on blue"
        )
        self.assertEqual(product["colour"], "blue")
        self.assertEqual(count, 1)

    def test_incidental_word_is_not_a_colour_correction(self):
        product, _ = self.resolve(
            "Pacevo grey t-shirt XS up to 1200 thanks size XL instead I read the label wrong"
        )
        self.assertEqual((product["colour"], product["size"]), ("grey", "XL"))

    def test_explicit_range(self):
        product, _ = self.resolve("Horavo gold watch priced from 4700 to 5000")
        self.assertTrue(4700 <= int(product["price"]) <= 5000)

    def test_model_alias_does_not_replace_category(self):
        product, _ = self.resolve("Northweft navy shirt size XS under 2000 Denim switch to Poplin")
        self.assertEqual(product["category"], "shirts")
        self.assertIn("Poplin", product["title"])

    def test_singular_category_suffix_allows_short_model_name(self):
        product, _ = self.resolve(
            "Urbanyx black hoodie size M under 1300 Fleece no Oversized no go back to Fleece"
        )
        self.assertIn("Fleece", product["title"])

    def test_prefetch_stays_reversible_after_courtesy(self):
        prefix = "Strydo green Drift running shoes size 7 under 8000 thank you"
        for suffix, size in [("", "7"), (" but actually size 8", "8"),
                             (" actually I am still undecided", None)]:
            product, count = self.resolve(prefix + suffix, prepare_early=True)
            self.assertEqual(product["size"] if product else None, size)
            self.assertEqual(count, 1)
