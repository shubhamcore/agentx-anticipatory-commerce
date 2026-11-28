# AgentX: Requirement-Confirmed Commerce

AgentX interprets shopping requests as words arrive, prepares matching products
through counted retrieval, and explains when a result can be released. Version
four adds explicit shopper confirmation of the current requirements, with
revision checks that prevent stale confirmations from authorizing a new choice.

The parser supports English and Hindi-English vocabulary, correction
supersession, title/model names, price bounds, exclusions and ambiguity. Ranking
prefers supported synonym readings before an explicitly requested price order.
Genuine unresolved ties still trigger clarification. Generic language fixes
restore all seven previously missed official public-dev answers without adding
request IDs or target product IDs to runtime rules.

On all 300 official public-dev requests, the unchanged evaluator measures 100%
final accuracy, zero wrong early displays and a score of 39.99 versus baseline
20.00. Default official earliness remains zero because those requests do not
contain explicit confirmations. This is public development evidence, not an
untouched hidden-test claim.

In a separate 200-request synthetic confirmation protocol, unchanged requirements
produce 100% final accuracy, zero wrong displays and four words of mean
earliness. On the original 1,040-case stress suite without confirmation, the
default makes zero wrong displays, avoiding the earlier heuristic's 400 failures.
When 200 requests change after confirmation, all final answers recover but all
200 earlier displays become wrong. We report this boundary separately: user
confirmation is authorization, not a prediction of an arbitrary future.

The statistical mode retains calibrated risk bounds and currently waits.
Calibration is bound to the runtime fingerprint so parsing or ranking changes
invalidate stale models. A local human-request form, private storage, second-person
label review and author-disjoint test-split instructions are prepared. No
human-written validation requests have yet been collected; earlier model-authored
tests are exposed regression data.

The runtime, 107 tests and evaluation use Python's standard library without
model API fees, GPU or inference-time network access. Ordinary CPU hosting has
a cost. The system targets the supplied 1,074-product kit; larger stores need
indexed retrieval and fresh evaluation.