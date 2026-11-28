"""Official entry point: counted prefetch, explainable conservative display."""
import os
import re
from pathlib import Path
from agentx.adapter import load_catalogue
from agentx.models import ModelVocabulary
from agentx.calibration import RiskCalibrator,source_fingerprint
from agentx.base_agent import Agent as PreparationAgent
from agentx.stopping import inspect_gate
from agentx.ranking import rank_candidates
from agentx.confirmation import confirmation_span,rejection_reason


class Agent(PreparationAgent):
    def __init__(self,tools):
        self.commit_mode=os.environ.get('AGENTX_POLICY','confirmed')
        if self.commit_mode not in ('confirmed','conservative','heuristic','safe','adaptive','finish_only'):
            raise ValueError('Unknown AGENTX_POLICY')
        super().__init__(tools)
        path=Path(os.environ.get('AGENTX_CATALOGUE',Path(__file__).parent/'official_kit'/'catalogue.csv'))
        self.model_vocabulary=ModelVocabulary(load_catalogue(str(path)))
        self.calibrator=RiskCalibrator(Path(__file__).parent/'models'/'commit_risk.json',
                                      expected_fingerprint=source_fingerprint(Path(__file__).parent))

    def start(self,request_id):
        super().start(request_id)
        self.early_commit=None
        self.final_reason='';self.final_status='READING'
        self.final_ranking=None
        self.requirement_revision=0;self._proposal_signature=None;self._prepared_at=0
        self._confirmation_checks={};self.confirmed_revision=None

    def observe(self,word):
        out=super().observe(word)
        # Proposals must respect model names as well as structured filters.
        cached=[]
        for key,rows in self.cache.items():
            if all(out['filters'].get(k)==v for k,v in key):
                cached=[p for p in rows if self.matcher.matches(p,self.cons) and self.model_vocabulary.matches(p,self.model_phrase)]
                break
        ranking=rank_candidates(cached,self.cons,self.parsed.words)
        frontier=ranking['frontier']
        self.candidate_count=len(frontier) if self.cache else None
        self.proposal=frontier[0]['id'] if len(frontier)==1 else None
        self.trace[-1].update(candidate_count=self.candidate_count,retrieved_candidate_count=len(cached),
                             proposal=self.proposal,model_phrase=self.model_phrase,
                             ranking_preferred_slots=ranking['ranked'][0]['preferred_slots'] if ranking['ranked'] else [])
        signature=(self.proposal,self.cons.key(),self.model_phrase)
        if signature!=self._proposal_signature:
            self.requirement_revision+=1;self._proposal_signature=signature
            self._prepared_at=len(self.parsed.words)
        self.trace[-1]['requirement_revision']=self.requirement_revision
        if self.commit_mode not in ('confirmed','conservative','heuristic'):return out
        self._current_filters=out['filters']
        gate=inspect_gate(self)
        self._confirmation_checks={key:gate['checks'][key] for key in
            ('evidence','unique_retrieved_candidate','no_conflicting_mentions','token_boundary','no_open_correction_or_filter')}
        self._confirmation_checks['understood_requirements']=not self._completion_issues()
        if self.commit_mode=='confirmed':
            span=confirmation_span(self.parsed.words)
            reasons=[key for key,passed in self._confirmation_checks.items() if not passed]
            rejected=rejection_reason(self.parsed.words,self.words)
            if rejected:reasons.append(rejected)
            confirmation_before_preparation=span is not None and self._prepared_at>span[0]
            if confirmation_before_preparation:reasons.append('requirements_changed_during_confirmation')
            commit=None
            if span and not reasons:
                commit=self.confirm(self.requirement_revision)
                out.update(commit)
            self.trace[-1].update(action='COMMIT' if commit and commit.get('commit') else 'WAIT',
                stopping={'eligible':not reasons,'checks':self._confirmation_checks,
                          'reason_codes':['explicit_current_requirements_confirmed'] if commit and commit.get('commit') else
                              reasons+(['explicit_confirmation_required'] if not span else []),
                          'release_basis':'explicit_shopper_confirmation','risk_probability_claimed':False},
                candidate_confidence=None,irreversible_commit=self.early_commit,
                confirmation_requested=span is not None,
                prior_confirmation_invalidated=self.confirmed_revision is not None and self.confirmed_revision!=self.requirement_revision)
            if 'commit' in out:self.trace[-1]['commit']=out['commit']
            return out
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

    def confirm(self,revision):
        """App integration: a shopper confirms the displayed requirement revision.

        Never auto-confirm. A stale revision, ambiguous candidate, or repeated
        confirmation cannot release a new product. The official evaluator does
        not call this method; observe() also accepts explicit natural phrases.
        """
        if self.commit_mode!='confirmed':
            return {'confirmation_accepted':False,'reason':'confirmation_policy_not_selected'}
        if self.finished or self.early_commit is not None:
            return {'confirmation_accepted':False,'reason':'request_finished_or_already_committed'}
        if revision!=self.requirement_revision:
            return {'confirmation_accepted':False,'reason':'stale_requirement_revision'}
        if not self._confirmation_checks or not all(self._confirmation_checks.values()) or self.proposal is None:
            return {'confirmation_accepted':False,'reason':'requirements_not_releaseable'}
        self.early_commit=self.proposal;self.current=self.proposal
        self.confirmed_revision=revision
        return {'commit':self.proposal,'confirmation_accepted':True,'confirmed_revision':revision}

    def _parse(self):
        filters=super()._parse()
        model_words=self.parsed.words
        # Old category words must not become model names in a replacement category.
        categories=self.cons.accepted.get('category',set())
        changed=[event['cue_index'] for event in self.parsed.correction_events
                 if event['slot']=='category' and event.get('cue_index') is not None
                 and not set(event.get('obsolete',[]))<=categories]
        if changed:model_words=model_words[max(changed)+1:]
        self.model_phrase=self.model_vocabulary.selected(model_words,categories) if hasattr(self,'model_vocabulary') else None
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
            requirement=re.split(r'\b(?:for|please|thank|thanks|if|as|i|confirm)\b',hard.group(1),maxsplit=1)[0]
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
        ranking=rank_candidates(hits,self.cons,self.parsed.words)
        self.final_ranking={'retrieved_matches':len(hits),'top_tie_count':ranking['top_tie_count'],
                            'price_preference':ranking['price_preference'],
                            'preferred_slots':ranking['ranked'][0]['preferred_slots'] if ranking['ranked'] else [],
                            'reason':ranking['explanation']}
        if ranking['top_tie_count']>1 and not choice_allowed and not ranking['price_preference']:
            self.finished=True;self.final_answer=None;self.final_status='NEEDS_CLARIFICATION'
            self.final_reason='multiple_exact_products';return None
        result=str(ranking['ranked'][0]['product']['id']) if ranking['ranked'] else None
        self.final_answer=result;self.finished=True
        self.final_reason='all_observed_constraints_checked' if result else 'no_exact_match'
        self.final_status='ANSWER' if result else 'NO_MATCH'
        return result

    def _retrieve(self,filters):
        rows=super()._retrieve(filters)
        phrase=getattr(self,'model_phrase',None)
        vocab=getattr(self,'model_vocabulary',None)
        return [p for p in rows if vocab is None or vocab.matches(p,phrase)]
