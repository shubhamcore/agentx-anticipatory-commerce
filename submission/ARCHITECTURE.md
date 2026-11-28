# AgentX - Architecture note

## Data and retrieval

Vocabulary construction reads catalogue attributes and title/model phrases,
then discards product rows. Runtime never reads development requests or target
labels. A counted category prefetch supplies rows for local filtering. Size,
colour, brand and model changes reuse a covering cache; category changes can
use a reserved final query. Default total budget: three calls.

## Prefix interpretation

Normalization covers punctuation, currency, Unicode digits and selected
Devanagari shopping forms. The stateless prefix parser maintains positive and
negative constraints, number phrases, price intersections and correction
supersession. Independent alternatives are retrieved as a union. Explicit model
phrases restrict matching to the appropriate title. Unsupported mandatory
requirements, conflicting readings and multiple exact products can trigger
clarification instead of arbitrary ranking.

## Early-release decision

Eligibility requires enough attributes, one retrieved product, no unresolved
cue or conflicting mention, complete tokens, a settling interval, and a
recognised closing frame. A separate calibrator bins candidate opportunities by
frame, lexical band and prior-correction state. It counts at most one opportunity
per request per bin. Product and request IDs are not prediction features.

Release also requires at least 30 reference requests and a 95% one-sided Wilson
upper error bound at most 0.01. Unknown/thin bins wait. Current fitted bins all
fail this threshold, so the default policy releases only at completion.
Lexical confidence, candidate probability, support and exact reason codes are
separate trace fields. An optional heuristic bypass demonstrates early points
and the resulting delayed-correction failures.

## Completion and validation

finish() rechecks every observed word and returns an ID or abstention reason.
An earlier wrong display remains penalised by the official evaluator even if
the final answer recovers. Source/model hashes were frozen before sealed B.
The linguistic parser hashes are unchanged between independent A and B.

## Evidence and limits

83 regression tests pass. Official public dev: 293/300 final answers, zero wrong
early commits, zero earliness, score about 39.06. Separately authored sealed B:
56/60 responses, with 42/46 answerable and 14/14 abstentions. Author was a model
agent blind to implementation; hidden competition performance is unknown.
Calibration bounds assume representative independent observations, which
correlated synthetic templates cannot establish for unseen traffic.

## Cost and scale

Core runtime uses the standard library, no paid model service or GPU. Prefix
re-parsing and scans over fetched category rows suit this 1,074-product kit.
Larger catalogues require indexed retrieval/count APIs and fresh measurements.