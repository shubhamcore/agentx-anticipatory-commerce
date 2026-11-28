"""Official entry point: counted prefetch, explainable conservative display."""
import os
import re
from pathlib import Path
from agentx.adapter import load_catalogue
from agentx.models import ModelVocabulary
from agentx.calibration import RiskCalibrator
from agentx.base_agent import Agent as PreparationAgent
from agentx.stopping import inspect_gate


class Agent(PreparationAgent):
    def __init__(self,tools):
        self.commit_mode=os.environ.get('AGENTX_POLICY','conservative')
        if self.commit_mode not in ('conservative','heuristic','safe','adaptive','finish_only'):
            raise ValueError('Unknown AGENTX_POLICY')
        super().__init__(tools)
        path=Path(os.environ.get('AGENTX_CATALOGUE',Path(__file__).parent/'official_kit'/'catalogue.csv'))
        self.model_vocabulary=ModelVocabulary(load_catalogue(str(path)))
        self.calibrator=RiskCalibrator(Path(__file__).parent/'models'/'commit_risk.json')

    def start(self,request_id):
        super().start(request_id)
        self.early_commit=None
        self.final_reason='';self.final_status='READING'

    def observe(self,word):
        out=super().observe(word)
        # Proposals must respect model names as well as structured filters.
        cached=[]
        for key,rows in self.cache.items():
            if all(out['filters'].get(k)==v for k,v in key):
                cached=[p for p in rows if self.matcher.matches(p,self.cons) and self.model_vocabulary.matches(p,self.model_phrase)]
                break
        self.candidate_count=len(cached) if self.cache else None
        self.proposal=cached[0]['id'] if len(cached)==1 else None
        self.trace[-1].update(candidate_count=self.candidate_count,proposal=self.proposal,model_phrase=self.model_phrase)
        if self.commit_mode not in ('conservative','heuristic'):return out
        self._current_filters=out['filters']
        gate=inspect_gate(self)
        risk=self.calibrator.predict(gate['family'],gate['raw_confidence'],bool(self.parsed.correction_events))
        gate['risk']=risk
        gate['reason_codes']+=[] if risk['allowed'] else [risk['reason']]
        action='WAIT'
        if gate['eligible'] and self.early_commit is None and (risk['allowed'] or self.commit_mode=='heuristic'):
            self.early_commit=self.proposal
            self.current=self.proposal
            out['commit']=self.proposal
            action='COMMIT'
        self.trace[-1].update(action=action,stopping=gate,irreversible_commit=self.early_commit)
        self.trace[-1]['candidate_confidence']=risk['candidate_confidence'] if gate['eligible'] else None
        self.trace[-1]['confidence_kind']='lexical_out_with_separate_candidate_probability'
        if 'commit' in out:self.trace[-1]['commit']=out['commit']
        return out

    def _parse(self):
        filters=super()._parse()
        self.model_phrase=self.model_vocabulary.selected(self.words,self.cons.accepted.get('category',())) if hasattr(self,'model_vocabulary') else None
        # Independent mentions are alternatives rather than a synonym phrase.
        # Search their union, instead of narrowing to an arbitrary first value.
        for slot in ('category','colour','size','brand'):
            live=[m for m in self.parsed.mentions if m.slot==slot and m.kind=='hard' and not m.superseded
                  and m.values & self.cons.accepted.get(slot,set())]
            if len({tuple(sorted(m.values)) for m in live})>1:
                filters.pop(slot,None)
                self.cons.primary.pop(slot,None)
        return filters

    def _completion_issues(self):
        text=' '.join(self.parsed.words)
        issues=[]
        if re.search(r"\b(not sure|undecided|can't decide|cannot decide|haven't decided|not decided|no preference yet|not chosen|still thinking|cannot settle|ask me first)\b",text):
            issues.append('unresolved_user_choice')
        for slot in ('category','colour','size','brand'):
            live=[m for m in self.parsed.mentions if m.slot==slot and m.kind=='hard' and not m.superseded
                  and m.values & self.cons.accepted.get(slot,set())]
            if len({tuple(sorted(m.values)) for m in live})>1 and not re.search(r'\b(or|either)\b',text):
                issues.append('conflicting_'+slot)
        unknown=set(self.parsed.unknown_tokens)
        hard=re.search(r'\b(?:must be|has to be|needs to be|must have|required|with)\s+(.+)',text)
        if hard:
            requirement=re.split(r'\b(?:for|please|thank|thanks|if|as|i)\b',hard.group(1),maxsplit=1)[0]
            unsupported=[w for w in requirement.split() if w in unknown and w not in {'please','thank','thanks','you','it','this','week','rupee','rupees','ceiling','limit','cap'}]
            if unsupported:issues.append('unsupported_required_attribute:'+','.join(unsupported[:4]))
        if re.search(r'\b(mandatory|certified|certification)\b',text) and unknown:
            issues.append('unverified_required_claim')
        if not self.cons.accepted.get('category') and not self.model_phrase:
            issues.append('category_unknown_or_missing')
        return issues

    def finish(self):
        if self.finished:return self.final_answer
        self._parse()
        issues=self._completion_issues()
        if issues:
            self.finished=True;self.final_answer=None
            self.final_reason=';'.join(issues);self.final_status='NEEDS_CLARIFICATION'
            return None
        hits=self._retrieve(self._parse())
        hits=[p for p in hits if self.matcher.matches(p,self.cons)]
        choice_allowed=bool(re.search(r'\b(either|or)\b',' '.join(self.parsed.words)))
        if len(hits)>1 and not choice_allowed:
            self.finished=True;self.final_answer=None;self.final_status='NEEDS_CLARIFICATION'
            self.final_reason='multiple_exact_products';return None
        ranked=self.matcher.rank(hits,self.cons)
        result=str(ranked[0]['id']) if ranked else None
        self.final_answer=result;self.finished=True
        self.final_reason='all_observed_constraints_checked' if result else 'no_exact_match'
        self.final_status='ANSWER' if result else 'NO_MATCH'
        return result

    def _retrieve(self,filters):
        rows=super()._retrieve(filters)
        phrase=getattr(self,'model_phrase',None)
        vocab=getattr(self,'model_vocabulary',None)
        return [p for p in rows if vocab is None or vocab.matches(p,phrase)]
