import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
from submission_agent import Agent
from evaluate import Tools
from agentx.calibration import RiskCalibrator,wilson_upper,cell_key

class V3Tests(unittest.TestCase):
    def agent(self,policy='conservative'):
        with patch.dict(os.environ,AGENTX_POLICY=policy):return Agent(Tools())
    def feed(self,a,text):
        a.start('test');return [a.observe(w) for w in text.split()]
    def test_unknown_calibration_cell_waits(self):
        c=RiskCalibrator();r=c.predict('never_seen',1.,False)
        self.assertFalse(r['allowed']);self.assertIsNone(r['candidate_confidence'])
    def test_zero_evidence_has_maximum_error_bound(self):self.assertEqual(wilson_upper(0,0),1.)
    def test_observed_errors_raise_error_bound(self):self.assertGreater(wilson_upper(10,100),wilson_upper(0,100))
    def test_sufficient_zero_error_evidence_can_allow_commit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'model.json';p.write_text(json.dumps({'cells':{cell_key('x',1.,False):{'n':1000,'errors':0}},'min_support':30,'max_error_upper':.01}))
            self.assertTrue(RiskCalibrator(p).predict('x',1.,False)['allowed'])
    def test_high_observed_risk_blocks_even_high_lexical_score(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'model.json';p.write_text(json.dumps({'cells':{cell_key('x',1.,False):{'n':1000,'errors':500}},'min_support':30,'max_error_upper':.01}))
            r=RiskCalibrator(p).predict('x',1.,False)
            self.assertFalse(r['allowed']);self.assertAlmostEqual(r['candidate_confidence'],.5)
    def test_heuristic_actually_can_commit_before_end(self):
        a=self.agent('heuristic');outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 if you have it')
        self.assertTrue(any(o.get('commit') for o in outs[:-1]))
    def test_calibrated_policy_refuses_same_unreliable_frame(self):
        a=self.agent();outs=self.feed(a,'Strydo green Drift running shoes size 7 under 8000 if you have it')
        self.assertFalse(any(o.get('commit') for o in outs))
        self.assertIn(a.trace[-1]['stopping']['risk']['reason'],{'empirical_error_bound_too_high','insufficient_calibration_support'})
    def test_instead_of_keeps_the_new_value(self):
        a=self.agent();self.feed(a,'white Strydo running shoes size 9 actually navy instead of white under 3000')
        self.assertEqual(a._parse()['colour'],'navy')
    def test_change_old_to_new(self):
        a=self.agent();self.feed(a,'grey Tanaro jeans size 30 below 1500 change grey to navy')
        self.assertEqual(a._parse()['colour'],'navy')
    def test_title_model_is_honoured(self):
        a=self.agent();self.feed(a,'Northweft olive jacket size M under 1800 Rain model actually Bomber model')
        self.assertEqual(a.finish(),'P0768')
    def test_incomplete_choice_abstains(self):
        a=self.agent();self.feed(a,'running shoes size eight')
        self.assertIsNone(a.finish());self.assertEqual(a.final_status,'NEEDS_CLARIFICATION')
    def test_unknown_required_feature_abstains(self):
        a=self.agent();self.feed(a,'headphones with certified underwater playback')
        self.assertIsNone(a.finish())
    def test_unsupported_category_abstains(self):
        a=self.agent();self.feed(a,'red electric kettle for the kitchen')
        self.assertIsNone(a.finish())
    def test_every_wait_has_machine_readable_reasons(self):
        a=self.agent();self.feed(a,'Strydo green running shoes size 7')
        self.assertTrue(all(t.get('stopping',{}).get('reason_codes') for t in a.trace))

if __name__=='__main__':unittest.main()
