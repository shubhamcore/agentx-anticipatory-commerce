# AgentX: Auditable Anticipatory Commerce

AgentX explores how a shopping assistant can prepare a product before a request
ends while avoiding premature displays. It predicts category, colour, size,
brand and price bounds word by word, supports title/model constraints, and keeps
an auditable record of why it commits or waits.

Catalogue-derived vocabularies support English and Hindi-English input,
corrections, exclusions and conservative spelling recovery. Runtime product
retrieval uses the organizer's counted search tool; only fetched rows are
filtered locally. Completion checks all observed constraints and can ask for
clarification instead of selecting an arbitrary product.

An initial closing-frame heuristic earned 0.22 words of average public-dev
earliness with zero wrong commits there. Broader development stress testing
exposed 400 wrong early displays across 1,040 cases. We retain those failures.
The current calibrator uses request-level development observations and rejects
all observed early-release bins at a 1% upper-error limit. The default therefore
earns zero earliness; safe early commitment remains an unresolved objective.

A separate model agent, blind to the implementation, authored open development
cases and two sealed sets. The pre-calibration policy scored 51/60 on sealed A,
with two wrong early displays. The final calibrated version scored 56/60 on
different sealed B, with zero wrong early displays, including 42/46 answerable
requests and 14/14 required abstentions. The parser was not tuned against either
sealed result. These are model-authored tests, not human or organizer hidden data.

On 300 official public-dev requests, the final policy returns 293 correct final
answers, with zero wrong early commits and an evaluator score near 39.06 versus
baseline 20.00. Strict ambiguity abstention trades some final accuracy for
avoiding arbitrary answers. Public dev influenced development.

Inference, tests and evaluation use Python's standard library with no model API
fee or GPU. Ordinary CPU hosting still has a cost. The contribution is the
correction-aware retrieval pipeline, explicit confidence limits and reproducible
evidence, rather than a claim of solved zero-risk anticipation.