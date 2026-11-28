# AgentX V6 evaluation

The official evaluator scored both V5 and V6 at 40.0000 on all 300 public development requests. Both answered 300/300 correctly, made zero wrong commits, averaged zero words early and used exactly one search per request. V6 had zero wasted searches. The separate CLI log matches every V6 request record from the controlled comparison.

| Public dev subset | Requests | V5 correct | V6 correct |
|---|---:|---:|---:|
| Plain | 177 | 177 | 177 |
| Correction | 55 | 55 | 55 |
| Late constraint | 50 | 50 | 50 |
| Hindi-English | 25 | 25 | 25 |

Tags overlap. Paired observe() mean/P95 latency was 1.197/2.822 ms for V5 and 0.932/2.086 ms for V6. These single-run measurements depend on machine load and exclude completion and its lookup. The independent official CLI run reported 2.44/5.39 ms for V6.

## Late requirements

The previously published model-authored suite was used to diagnose failures. V6 went from 147/160 to 151/160 across the suite. The tagged late-constraint subset improved from 3/6 to 6/6 and the exclusion subset from 6/9 to 9/9. One failure involved a late numeric size after a short clause. The other two involved negative model references that V5 used as positive title filters. Correcting these rules also recovered one additional case outside the tagged late-constraint subset. The remaining nine misses include late corrections. These are exposed regression examples. Human-written validation remains at zero.

## Commitment and search experiments

The synthetic experiment places the same spoken sign-off before four continuations of a product request. They leave intent unchanged, correct the size, add an unsupported mandatory requirement, or express unresolved ambiguity. It reuses the V5 seed and final product families, so treat it as a targeted stress diagnostic.

| Policy on 192 matched-prefix requests | Correct final outcomes | Wrong commits | Mean words early | Score |
|---|---:|---:|---:|---:|
| V6 default | 192 | 0 | 0 | 40.0000 |
| V6 optional reversible prefetch | 192 | 0 | 0 | 40.0000 |
| Experimental “that is all” commit | 96 | 144 | 1.00 | -52.1151 |

A policy observing the shared prefix receives identical information for every continuation. The organizer interface provides finish() as the authoritative completion signal. V6 releases only at that point. This preserves zero early wrong commits for arbitrary continuations, while final correctness still depends on parsing and search. Both V5 and V6 also passed 1,040/1,040 historical stress cases with zero wrong displays.

An application can enable reversible category prefetch with Agent(tools, prepare_early=True). It counts a search for a confident single category and can reuse those rows after a size or model change. It sends a new counted query when the final constraints require another category. Prefetch scored 39.9933 on public dev because this happened once. The default therefore retains deferred retrieval. Neither option improves competition earliness.

## Verification

Run python run_all.py to check all organizer kit hashes, 114 unit and integration tests, source fingerprints and the unchanged official evaluator. Run python scripts/benchmark_v6.py for the paired experiments and category results. The experimental early release control lives in the benchmark script. The competition runtime reads no evaluation records or outcome labels.
