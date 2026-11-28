"""Explicit confirmation of the current requirement revision, not a risk score."""
PHRASES=(('confirm','these','requirements'),('confirm','my','requirements'),
         ('confirm','my','filters'),('confirm','this','selection'),('confirm','my','selection'))

def confirmation_span(words):
    for phrase in PHRASES:
        if len(words)>=len(phrase) and tuple(words[-len(phrase):])==phrase:
            return len(words)-len(phrase),len(words)
    return None

def rejection_reason(normalized_words,raw_words):
    span=confirmation_span(normalized_words)
    if span is None:return None
    prefix=normalized_words[max(0,span[0]-4):span[0]]
    if set(prefix)&{'not','no','never',"don't",'dont','without','unless','if'}:
        return 'confirmation_negated_or_conditional'
    if len(prefix)>=2 and tuple(prefix[-2:]) in {('can','you'),('could','you'),('how','to')}:
        return 'confirmation_is_a_question'
    raw=' '.join(raw_words)
    if raw.rstrip().endswith('?'):return 'confirmation_is_a_question'
    # Quoted instructions are text about confirmation, not the shopper's action.
    recent=' '.join(raw_words[-4:])
    if any(q in recent for q in ('"','“','”')):return 'confirmation_is_quoted'
    return None
