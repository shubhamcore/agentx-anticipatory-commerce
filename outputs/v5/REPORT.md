# AgentX V5 evaluation

The unchanged official evaluator awarded 40.0000 on 300 public development requests. A paired rerun of V4 scored 39.9933. Removing the one wasted search explains the full 0.0067-point gain. Neither competition run made an early display.

| Public subset | Requests | V4 score | V5 score | V5 correct | Wrong displays |
|---|---:|---:|---:|---:|---:|
| Plain | 177 | 40.0000 | 40.0000 | 177 | 0 |
| Correction | 55 | 39.9636 | 40.0000 | 55 | 0 |
| Late constraint | 50 | 40.0000 | 40.0000 | 50 | 0 |
| Hindi-English | 25 | 40.0000 | 40.0000 | 25 | 0 |

Tags overlap. Both versions were accurate on every public row. V4 averaged 1.00333 searches/request and V5 averaged 1.00000. Both achieved mean earliness and early share of zero. Paired run mean/P95 observe latency was 1.254/2.591 ms for V4 and 0.919/2.089 ms for V5. Timings exclude finish(), including V5's counted lookup. The separate official CLI run recorded 1.21/2.87 ms. These single-run measurements depend on machine load.

## Choosing a policy

Seed 813901 selects 96 distinct brand/colour/category families from the catalogue. The first 48 supply training requests, the next 24 supply selection requests, and the last 24 supply final evaluation requests. Each family supplies eight cases. Matched prefixes precede unchanged intent, a size correction, an unsupported constraint or an undecided shopper. The final cohort uses a different correction phrase and availability tail. The generator and language patterns share an author. The split tests transfer across product families within these synthetic scenarios.

| Validation policy | Correct / 192 | Wrong commits | Score |
|---|---:|---:|---:|
| V4 explicit confirmation | 144 | 72 | -5.3869 |
| Closing phrase rule | 96 | 144 | -50.9825 |
| Estimated reward minus error penalty | 192 | 0 | 40.0000 |
| Same estimate plus zero observed errors, support and Wilson bound | 192 | 0 | 40.0000 |
| Safe completion with deferred retrieval | 192 | 0 | 40.0000 |

For one eligible opportunity per request, offline fitting estimates the expected rewarded remaining fraction and the probability of choosing a candidate that the eventual requirements invalidate. Training labels and remaining lengths enter fitting only. The online experiment uses the observed gate, closing family, correction state and fitted table. The gain estimate assumes the final answer recovers. Official evaluation additionally accounts for premature displays that replace an abstention. Safe completion won the recorded tie-break. Its interface keeps parsing incoming words and performs the counted lookup at completion.

## Calibration and release boundary

Training had 384 requests. In each of two supported cells, 144/192 first proposals conflicted with the eventual intent. Estimated error was 0.7487. Both estimated gains were negative. On validation, estimates covered all 192 opportunities. Brier score was 0.1875 and the weighted absolute calibration gap across cells was 0.0013. The generated ratio of endings fixes the error prevalence in both sets. A constant 0.75 prediction achieves essentially the same Brier score. These results give no demonstrated discrimination or reliable real-traffic risk estimate. The Wilson bounds also assume independence that shared prefixes violate.

The selected source and model hashes were recorded before the final run. The separate 192-request final cohort gave V4 144/192 correct, 72 wrong commits and 0.50 words early on average. V5 returned all 192 intended answers or abstentions with zero wrong commits and zero earliness. On ambiguous or unsupported cases the official harness falls back to the last displayed product when finish() abstains. That explains V4's lost final accuracy on this set.

## Other regression evidence

V5 passed 1,040/1,040 historical generated stress requests, 200/200 unchanged confirmations and 200/200 post-confirmation changes. All three groups had zero wrong commits and zero earliness. The prior 160 model-authored examples gave 147 correct answers or abstentions, including 28/28 ambiguity cases, 6/9 exclusions, 6/6 Hindi-English cases, 3/6 late constraints and 47/54 late corrections. Equal-rank ambiguity and explicit price preferences also have unit tests. Full overlapping category metrics are in comparison.json. Human validation count is zero.

## Verification

The full unittest run passed 109 tests, including all 107 previous tests. New regressions check an identical confirmed prefix followed by different eventual sizes, the counted single-search completion and the actual query used for a multi-valued colour. All official kit files matched the archived SHA-256 hashes. verify_v5.py compares two independently executed official logs, recomputes scores and verifies the frozen source. Public dev was previously used to repair V4 and remains development evidence. Neither hidden traffic nor human-authored final data were available.
