"""Conservative early-display gates. No claim of arbitrary-future certainty."""
import re

INTERRUPTERS={'no','nahi','sorry','actually','wait','change','correction','meant',
              'instead','rather','oops','matlab','make','switch','replace',
              'size','uk','waist','under','budget','max','below','within','from','brand'}

def inspect_gate(agent):
    pr=agent.parsed
    tail=pr.words[len(pr.words)-pr.since_last_value:] if pr.since_last_value else []
    phrase=' '.join(tail)
    family=next((name for pattern,name in [
        (r'\bif you\b','availability_tail'),(r'\bnothing too\b','style_tail'),
        (r'\bneed it\b','delivery_tail'),(r'\bthank you\b','thanks_tail'),
        (r'\bas a gift\b','gift_tail')] if re.search(pattern,phrase)),None)
    ambiguous=[]
    for slot,state in pr.slots.items():
        live=[m for m in pr.mentions if m.slot==slot and m.kind=='hard' and not m.superseded
              and m.values & agent.cons.accepted.get(slot,set())]
        if len(live)>1 and len({tuple(sorted(m.values)) for m in live})>1:ambiguous.append(slot)
    cats=agent.cons.accepted.get('category',set());required={'category','colour'}
    if any(agent.parser.lex.sizes_by_category.get(c) for c in cats):required.add('size')
    raw=min((s.confidence for s in pr.slots.values()),default=0.0)
    pending=pr.pending_negation or bool(set(tail)&INTERRUPTERS)
    checks={'evidence':required<=set(agent._current_filters) and agent.cons.n_hard()>=3,
        'unique_retrieved_candidate':agent.candidate_count==1 and agent.proposal is not None,
        'no_conflicting_mentions':not ambiguous,'token_boundary':pr.last_token_complete,
        'no_open_correction_or_filter':not pending,'settled':pr.since_last_value>=2,
        'recognized_closing_frame':family is not None,'lexical_evidence':raw>=.90}
    return {'eligible':all(checks.values()),'checks':checks,'family':family or 'none',
            'raw_confidence':raw,'ambiguous_slots':ambiguous,
            'reason_codes':[k for k,v in checks.items() if not v]}
