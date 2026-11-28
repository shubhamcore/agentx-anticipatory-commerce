# v4 evaluation and reproduction

The official evaluate.py, search.py and catalogue remain unchanged. All 300 public
development requests were rerun. Default confirmed mode: 300/300 final answers,
0 wrong early displays, 0.00 words early,
score 39.9933, searches/request 1.0033.
The official baseline scores 20.00.

The seven v3 failures were five preferred-synonym alternatives, one stale category
word misread as a model after a correction, and an absent wristwatch alias.
See docs/RANKING.md. Public dev influenced these repairs; 300/300 is development
evidence, not an untouched hidden-test estimate.

## Early-display scope

The original 1,040 generated cases contain 480 late corrections, 480 controls and
80 ambiguities. v3's heuristic made 400 wrong displays. The v4 confirmed policy
makes 0 on this set and earns zero earliness there.
No shopper confirmation was supplied in those requests.

In 200 separately generated confirmation-protocol cases, unchanged intent gives
100% final accuracy,
0 wrong displays and
4.00 words of mean earliness.
In 200 requests changed after confirmation, final accuracy is
100%, but there are
200 wrong earlier displays. The invalidated confirmation is flagged;
the original penalty cannot be erased. These sets must be reported separately.

This is a changed interaction contract, not a solution for unknown arbitrary
continuations or ordinary-request early commitment. The default official-dev
earliness remains zero.

## Human and previous model-authored validation

Zero human-written requests have been collected. The collection form, private
storage, label-review requirements and author-disjoint split tool are ready.
The seven transport/validation tests use synthetic fixtures and are not human data.

The open 40-case model set and earlier 60-case A/B sets are exposed regression
data. Their new runs are labelled accordingly. Historical v3 sealed results and
hashes remain unchanged; they do not validate v4 as an unseen implementation.
No independent human or organizer hidden test has been run for v4.

## Reproduce

```sh
python run_all.py
python scripts/benchmark_v4.py
```

The v4 release freeze records the exact runtime, fitted model and benchmark hash.
The benchmark includes every official request, baseline and policy comparison,
separate stress/confirmation diagnostics and per-request logs. Human data remain
private and cannot be silently introduced as training or claimed as collected.
