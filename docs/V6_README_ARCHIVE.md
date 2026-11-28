# AgentX V6 | Anticipatory commerce

V6 handles late measured-size clauses and explicitly excluded product models. The official entry point is **submission_v6.py**. It updates constraints with every word and displays a product only when the evaluator calls finish().

| Evidence | V5 | V6 |
|---|---:|---:|
| Official public-dev answers | 300/300 | 300/300 |
| Public-dev wrong commits | 0 | 0 |
| Public-dev mean words early | 0 | 0 |
| Official public-dev score | 40.00 | 40.00 |
| Model-authored late-constraint regression | 3/6 | 6/6 |
| All model-authored regressions | 147/160 | 151/160 |

The optional prepare_early=True app mode performs a counted category search before all constraints arrive. It reuses cached rows across size changes and repeats the search if the category changes. Prefetch added one lookup across 300 public requests, so the official default defers the query. An experimental text sign-off rule made 144 wrong commits on 192 synthetic matched-prefix requests. Both V6 release modes made zero. Human validation remains pending.

~~~sh
python scripts/fetch_official_kit.py
python run_all.py
python scripts/benchmark_v6.py
python official_kit/evaluate.py --agent submission_v6.py
~~~

[Full results](outputs/v6/REPORT.md) · [Metrics by category](outputs/v6/comparison.json) · [Architecture](submission/v6/ARCHITECTURE.md) · [Submission materials](submission/v6/) · [Human collection](human_validation/INSTRUCTIONS.md)

V5 is preserved on archive/v5. Versioned outputs and demos retain their original evaluation context.
