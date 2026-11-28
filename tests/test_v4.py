import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
from submission_agent import Agent
from evaluate import Tools
from agentx.ranking import rank_candidates
from agentx.candidates import Constraints
from agentx.calibration import RiskCalibrator

class V4Tests(unittest.TestCase):
    def a(self):
        with patch.dict(os.environ,AGENTX_POLICY='confirmed'):return Agent(Tools())
    def feed(self,a,text):
        a.start('test');return [a.observe(w) for w in text.split()]
    def test_synonym_preference_beats_lower_price(self):
        c=Constraints(accepted={'colour':{'navy','blue'}},primary={'colour':'navy'})
        rows=[{'id':'cheaper','colour':'blue','price':1},{'id':'right','colour':'navy','price':100}]
        ranking=rank_candidates(rows,c,[])
        self.assertEqual([p['id'] for p in ranking['frontier']],['right'])
    def test_true_tie_is_not_resolved_by_arbitrary_id(self):
        rows=[{'id':'A','colour':'black','price':100},{'id':'B','colour':'black','price':80}]
        r=rank_candidates(rows,Constraints(),[]);self.assertEqual(r['top_tie_count'],2)
        self.assertIsNone(r['price_preference'])
    def test_explicit_cheapest_preference(self):
        rows=[{'id':'A','price':100},{'id':'B','price':80}]
        r=rank_candidates(rows,Constraints(),['cheapest'])
        self.assertEqual(r['ranked'][0]['product']['id'],'B')
    def test_category_replacement_does_not_invent_model(self):
        a=self.a();self.feed(a,'navy Loomsy shirt size M under 2300 actually dress')
        a._parse();self.assertIsNone(a.model_phrase)
        self.assertIsNotNone(a.finish())
    def test_wristwatch_alias(self):
        a=self.a();self.feed(a,'golden Wavlo wristwatch below 1500')
        self.assertEqual(a._parse()['category'],'watches');self.assertIsNotNone(a.finish())
    def test_genuine_model_phrase_survives_same_category_correction(self):
        a=self.a();self.feed(a,'Northweft olive Rain jacket size M under 1800 actually Bomber jacket')
        self.assertEqual(a.finish(),'P0768')
    def test_confirmation_earns_earliness_before_courtesy_tail(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 confirm these requirements thank you very much')
        positions=[i for i,o in enumerate(outs) if o.get('commit')]
        self.assertEqual(len(positions),1);self.assertLess(positions[0],len(outs)-1)
        self.assertEqual(outs[positions[0]]['commit'],a.finish())
        self.assertFalse(a.trace[positions[0]]['stopping']['risk_probability_claimed'])
    def test_polite_endings_are_not_confirmation(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 if you have it actually size 8')
        self.assertFalse(any(o.get('commit') for o in outs));self.assertIsNotNone(a.finish())
    def test_confirmation_of_ambiguous_requirements_is_blocked(self):
        a=self.a();outs=self.feed(a,'running shoes size eight confirm these requirements please')
        self.assertFalse(any(o.get('commit') for o in outs));self.assertIsNone(a.finish())
    def test_stale_revision_is_rejected(self):
        a=self.a();self.feed(a,'Strydo green Drift running shoes size 7 under 8000')
        old=a.requirement_revision
        for w in 'actually size 8'.split():a.observe(w)
        self.assertFalse(a.confirm(old)['confirmation_accepted'])
    def test_confirmation_does_not_mask_unsupported_requirements(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 must be waterproof confirm these requirements')
        self.assertFalse(any(o.get('commit') for o in outs))
    def test_post_confirmation_change_is_flagged_and_final_rechecked(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 confirm my filters actually size 8')
        committed=next(o['commit'] for o in outs if o.get('commit'))
        self.assertNotEqual(committed,a.finish())
        self.assertTrue(a.trace[-1]['prior_confirmation_invalidated'])
    def test_mismatched_calibration_is_fail_closed(self):
        risk=RiskCalibrator(ROOT/'models/commit_risk.json',expected_fingerprint='different-code')
        result=risk.predict('availability_tail',.95,False)
        self.assertFalse(result['allowed']);self.assertIsNone(result['candidate_confidence'])
        self.assertEqual(result['reason'],'calibration_runtime_mismatch')
    def test_negated_confirmation_is_not_authorization(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 do not confirm these requirements')
        self.assertFalse(any(o.get('commit') for o in outs))
        self.assertIn('confirmation_negated_or_conditional',a.trace[-1]['stopping']['reason_codes'])
    def test_quoted_confirmation_is_not_authorization(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 "confirm these requirements"')
        self.assertFalse(any(o.get('commit') for o in outs))
    def test_confirmation_question_waits(self):
        a=self.a();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 can you confirm these requirements?')
        self.assertFalse(any(o.get('commit') for o in outs))
    def test_generic_category_family_does_not_invent_a_preference(self):
        c=Constraints(accepted={'category':{'running shoes','sandals'}},primary={'category':'running shoes'})
        rows=[{'id':'A','category':'running shoes','price':100},{'id':'B','category':'sandals','price':80}]
        r=rank_candidates(rows,c,['footwear'])
        self.assertEqual(r['top_tie_count'],2)

if __name__=='__main__':unittest.main()
