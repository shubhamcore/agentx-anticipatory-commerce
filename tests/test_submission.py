"""Regression tests using the real counted tool interface and independent cases."""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'official_kit'))
from submission_agent import Agent
from agentx.adapter import load_catalogue
from agentx.candidates import Constraints, Matcher, _norm_size
from agentx.normalise import parse_number_phrase, parse_number_token
import evaluate as official


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'AGENTX_EARLY':'1', 'AGENTX_SETTLE_WORDS':'1', 'AGENTX_SEARCH_BUDGET':'3'})
        self.env.start()
        self.tools = official.Tools()
        self.agent = Agent(self.tools)
        self.agent.start('independent-test')

    def tearDown(self):
        self.env.stop()

    def filters(self, text):
        self.agent.words = text.split()
        return self.agent._parse()

    def feed(self, text):
        return [self.agent.observe(w) for w in text.split()]

    def test_english_numbers(self):
        for tokens, expected in [('one thousand five hundred',1500), ('forty five hundred',4500),
                                 ('six thousand five hundred',6500), ('two thousand',2000)]:
            with self.subTest(tokens=tokens): self.assertEqual(parse_number_phrase(tokens.split()), expected)

    def test_hindi_numbers(self):
        for tokens, expected in [('saadhe teen hazaar',3500), ('dhai hazaar',2500), ('satrah sau',1700)]:
            with self.subTest(tokens=tokens): self.assertEqual(parse_number_phrase(tokens.split()), expected)

    def test_currency_and_decimal_k(self):
        self.assertEqual(parse_number_token('₹1,750'),1750)
        self.assertEqual(parse_number_token('0.8k'),800)

    def test_budget_does_not_swallow_following_size(self):
        f=self.filters('blue jeans under 2500, 32 waist')
        self.assertEqual(f['max_price'],2500)
        self.assertEqual(f['size'],'32')

    def test_not_more_than_is_budget(self):
        self.assertEqual(self.filters('grey headphones not more than rs 1300')['max_price'],1300)

    def test_forward_waist(self): self.assertEqual(self.filters('waist 34 jeans')['size'],'34')
    def test_postfix_shoe_size(self): self.assertEqual(self.filters('running shoes das number')['size'],'10')
    def test_postfix_letter_size_not_plural(self): self.assertEqual(self.filters('jacket S size')['size'],'s')
    def test_s_before_category_not_lost(self): self.assertEqual(self.filters('S size navy tee')['size'],'s')
    def test_extra_large(self): self.assertEqual(self.filters('shirt size extra large')['size'],'xl')
    def test_double_xl(self): self.assertEqual(self.filters('double XL shirt')['size'],'xxl')
    def test_elliptical_numeric_correction(self): self.assertEqual(self.filters('size nine actually seven sneakers')['size'],'7')
    def test_elliptical_letter_correction(self): self.assertEqual(self.filters('size M oops XS kurta')['size'],'xs')
    def test_make_that_correction(self): self.assertEqual(self.filters('white make that red shirt')['colour'],'red')
    def test_hindi_correction(self): self.assertEqual(self.filters('navy nahi olive green shirt')['colour'],'olive')
    def test_category_phrases(self):
        for text, value in [('casual shoes','sneakers'),('running sneakers','running shoes'),
                            ('hooded sweatshirt','hoodies'),('trackpants','track pants')]:
            with self.subTest(text=text): self.assertEqual(self.filters(text)['category'],value)

    def test_parser_is_stateless_after_range(self):
        self.filters('between 1200 and 2500')
        f=self.filters('black cap')
        self.assertNotIn('min_price',f)
        self.assertNotIn('max_price',f)

    def test_fractional_size_is_not_truncated(self):
        self.assertNotEqual(_norm_size('9.5'),_norm_size('9'))
        self.assertEqual(_norm_size('UK 9.0'),_norm_size('9'))

    def test_price_cache_key_keeps_decimals(self):
        self.assertNotEqual(Constraints(price_max=99.1).key(),Constraints(price_max=99.9).key())

    def test_no_match_abstains_without_relaxing_budget(self):
        self.feed('black running shoes under 1')
        self.assertIsNone(self.agent.finish())

    def test_every_lookup_is_counted(self):
        self.feed('black Strydo running shoes size nine under 8000 for my friend')
        self.agent.finish()
        self.assertEqual(self.agent.searches,self.tools.searches)
        self.assertLessEqual(self.tools.searches,3)

    def test_finish_checks_words_after_commit(self):
        # Independent product pair from catalogue; no target memorisation.
        import search
        rows=search.load_catalogue()
        a=next(p for p in rows if p['category']=='running shoes')
        b=next(p for p in rows if p['category']==a['category'] and p['brand']==a['brand']
               and p['colour']==a['colour'] and p['size']!=a['size'])
        prefix=f"{a['brand']} {a['colour']} running shoes size {a['size']} under 20000 for my friend"
        self.feed(prefix)
        self.feed(f"actually size {b['size']}")
        final=self.agent.finish()
        self.assertIsNotNone(final)
        got=next(p for p in rows if p['product_id']==final)
        self.assertEqual(got['size'],b['size'])
        self.assertEqual(len(self.agent.words),len((prefix+f" actually size {b['size']}").split()))

    def test_pending_correction_and_budget_wait(self):
        for text in ['navy Strydo sandals size 9 up to',
                     'navy Strydo sandals size 9 no change that',
                     'navy Strydo sandals size 9 sorry I meant UK']:
            self.agent.start('pending')
            outputs=self.feed(text)
            self.assertNotIn('commit',outputs[-1])

    def test_search_cache_resets_per_request(self):
        for request in ('one','two'):
            self.agent.start(request)
            self.feed('blue cap under 900')
            self.agent.finish()
        self.assertEqual(self.tools.searches,2)

    def test_cached_answer_reused(self):
        self.feed('black running shoes size 9 under 8000')
        self.agent.finish()
        n=self.tools.searches
        self.agent.finish()
        self.assertEqual(self.tools.searches,n)

    def test_zero_search_budget_rejected(self):
        with patch.dict(os.environ,{'AGENTX_SEARCH_BUDGET':'0'}):
            with self.assertRaises(ValueError): Agent(self.tools)

    def test_budget_one_uses_only_final_search(self):
        with patch.dict(os.environ,{'AGENTX_SEARCH_BUDGET':'1'}):
            a=Agent(self.tools); a.start('budget')
            for w in 'black running shoes size 9 under 8000 for my friend'.split(): a.observe(w)
            a.finish()
        self.assertEqual(self.tools.searches,1)

    def test_no_development_file_read_at_runtime(self):
        import builtins
        real_open=builtins.open
        def checked(path,*args,**kwargs):
            if 'dev.jsonl' in str(path) or 'outputs' in str(path):
                raise AssertionError('runtime read development labels')
            return real_open(path,*args,**kwargs)
        with patch('builtins.open',checked):
            a=Agent(self.tools); a.start('anything')
            for word in 'silver watch under 5000 please'.split(): a.observe(word)
            a.finish()

    def test_catalogue_rows_not_retained(self):
        self.assertEqual(self.agent.parser.lex.rows,[])
        self.assertEqual(self.agent.matcher.rows,[])

    def test_unknown_words_never_invent_filter(self):
        self.assertEqual(self.filters('zzzz qqqq'),{})

    def test_empty_request_does_not_crash(self):
        self.agent.finish()
        self.assertEqual(self.tools.searches,0)

    def test_invalid_catalogue_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'catalogue.csv'
            p.write_text('product_id,category,colour,size,brand,price\nP1,cap,blue,,x,nan\n')
            with self.assertRaises(ValueError): load_catalogue(str(p))


if __name__ == '__main__': unittest.main()
