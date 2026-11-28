# Complete v4 benchmark

## Official public development set

All 300 requests were rerun with the unchanged official evaluator and baseline.
Confirmed mode: 300/300 final answers, 0 wrong early displays,
0.00 mean words early, score 39.9933 versus baseline
20.00, and 1.0033 searches/request.
Public dev influenced the repairs; this is not unseen generalization evidence.

## Distinct protocol diagnostics

Original 1,040-case generated stress without confirmation: 100% final responses,
zero wrong early displays and zero earliness. The earlier v3 heuristic's 400 wrong
displays are retained in historical reports.

Explicit confirmation with unchanged requirements: 200/200 final answers,
zero wrong displays and 4.00 mean words early.
Changed requirements after confirmation: 200/200 final answers, but
200 wrong earlier displays and zero rewarded earliness.
These synthetic protocols are separate from the official score and must not be
merged into a favourable headline.

## Human and exposed model-authored data

Human-written validation count is zero. The local form, private storage,
authorship declaration, label-review requirements and author-disjoint split
tool are ready. Real people must supply the data. Machine test fixtures are
not counted as human requests.

Earlier model-authored open/A/B sets are exposed regression data. Their current
results remain 40/40, 51/60 and 56/60 respectively. No new untouched human or
organizer hidden evaluation has been run. Historical v3 source/test freezes
remain preserved separately from the v4 release freeze.

## Reproducibility and limits

Run python run_all.py for the kit hash check, 107 tests, runtime/model audit
and all-request official run. Run python scripts/benchmark_v4.py for policy,
stress and protocol diagnostics. Exact source/model/benchmark hashes are frozen.
Probability calibration is still a limited development estimate; explicit
shopper confirmation is authority to release, not a statistical guarantee.
Ordinary-request early commitment remains unresolved under the strict risk gate.