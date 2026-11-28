# AgentX V5 | Anticipatory commerce

AgentX interprets a shopping request as each word arrives. The competition entry **submission_v5.py** checks the completed constraints before retrieving and displaying a product. It uses Python's standard library, the official counted search tool and the supplied catalogue vocabulary.

| Official public dev, 300 requests | V4 confirmed | V5 competition |
|---|---:|---:|
| Correct final answers | 300 | 300 |
| Wrong displays | 0 | 0 |
| Mean words early / early share | 0 / 0% | 0 / 0% |
| Total wasted searches | 1 | 0 |
| Mean / P95 ms per observed word | 1.254 / 2.591 | 0.919 / 2.089 |
| Official score | 39.9933 | 40.0000 |

The score gain comes from eliminating one unnecessary lookup. An early-display rule made 144 wrong commits on 192 matched-prefix validation requests. V4 shopper confirmation made 72. Two fitted policies declined every opportunity. The selected V5 competition policy uses the safe completion strategy. V4's explicit confirmation API remains available in submission_agent.py.

## Reproduce

~~~sh
python scripts/fetch_official_kit.py
python run_all.py
python scripts/v5_experiment.py fit
python scripts/v5_experiment.py final
python scripts/v5_calibration_report.py
python official_kit/evaluate.py --agent submission_v5.py
~~~

The training, selection and final synthetic sets use different catalogue product families. Selection records source hashes before final evaluation. On the 192-request synthetic final set, V5 had 192 correct final answers or abstentions and zero wrong commits. The prior model-authored regression set scored 147/160. Human validation is pending. The evaluator's latency metric measures observe() and excludes the search during finish().

[Evaluation and calibration report](outputs/v5/REPORT.md) · [Full metrics by category](outputs/v5/comparison.json) · [Architecture](submission/v5/ARCHITECTURE.md) · [Submission materials](submission/v5/) · [Human collection instructions](human_validation/INSTRUCTIONS.md)

V4 is preserved on branch archive/v4 at fb4fd6cc150c61ac5e7148116ba43f02de0657dc. Root-level legacy demos, EVALUATION.md and CONFIDENCE.md describe V4. Current release artifacts live under submission/v5 and outputs/v5.
