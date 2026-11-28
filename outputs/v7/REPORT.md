# AgentX V7 benchmark and early-release audit

The unchanged official evaluator awarded **40.00** on all 300 public development requests, equal to V6 and above the supplied baseline of 20.00. V7 returned 300/300 correct products, zero wrong commits, zero words early, and one counted search per request with zero waste. The independent CLI run reported 1.03 ms mean and 2.25 ms P95 per observed word. The timing excludes finish(), which performs the default lookup. Both versions had perfect final accuracy for each of the plain, correction, late-constraint and Hindi-English public subsets.

## Robustness changes

V7 improved exposed model-authored regression results from 151/160 to **160/160**. It resolves repeated revisions, ignores common prose words that fuzzy-match colours, supports explicit price ranges and distinguishes title model names from competing category aliases. It retains the six late-constraint repairs checked in V6 and passed the 1,040-case historical stress suite. These labeled fixtures informed development, so they measure regression coverage. Human-written validation remains pending.

## Early release experiments

All three alternatives search through the official counted category tool and consider only a uniquely eligible product. They release once per request after two stable words, after four stable words, or after two stable words plus a recognized closing phrase. They use only observed words at decision time. The offline script obtains the final outcome and search counts in the same replay, then computes the official score under the counterfactual release decision.

| Policy | Public-dev releases | Public wrong commits | Public mean words early | Public score | Wrong commits on 192 stress requests |
|---|---:|---:|---:|---:|---:|
| Unique and stable for two words | 148 | 7 | 0.49 | 39.7481 | 144 |
| Unique and stable for four words | 31 | 0 | 0 | 39.9933 | 144 |
| Unique and stable plus closing phrase | 7 | 0 | 0 | 39.9933 | 144 |
| V7 default | 0 | 0 | 0 | 40.0000 | 0 |

A release can occur on the last word and earn zero earliness. The lower-score variants also spent one extra search on public dev because category prefetch could not serve a category change. The stress set reuses the earlier generated product families with matched continuations. Its mix of corrections, disqualifying constraints and abstentions is intentionally severe. Its error rates characterize those cases. Real-traffic rates remain unknown.

For each of 109 genuinely early public releases under the two-word rule, the audit also constructs a continuation that begins with the same observed prefix and then expresses unresolved intent. With that continuation the completion agent correctly abstains. Any product already shown at the shared decision point would be wrong. Four words and closing phrases also failed this challenge in the stress set. The evaluator sends no pre-completion signal that locks the shopper's requirements, so V7 keeps display tied to finish(). The optional application prefetch mode remains reversible and earns no official earliness.

## Reproduce

Run `python run_all.py` for organizer hashes, 120 tests, saved-result verification and the official public-dev run. Run `python scripts/benchmark_v7.py` for policy diagnostics and the V6 comparison. The benchmark includes category breakdowns, raw scores, counts and source hashes in comparison.json. The organizer's hidden evaluation and placement remain unknown.
