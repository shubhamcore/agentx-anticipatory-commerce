# AgentX V7 | Anticipatory commerce

AgentX interprets evolving shopping requirements and retrieves products through the official counted search interface. V7 adds explicit revision phrases, price-range parsing, shorter catalogue model names and better separation of model and category terms. The competition entry is **submission_v7.py**.

| Evidence | V6 | V7 |
|---|---:|---:|
| Public-dev correct final answers | 300/300 | 300/300 |
| Public-dev wrong commits | 0 | 0 |
| Mean words early | 0 | 0 |
| Official public-dev score | 40.00 | 40.00 |
| Exposed model-authored regression | 151/160 | 160/160 |

The two-word stability rule earned 0.49 words early on public dev but made seven wrong commits and scored 39.7481. The four-word and sign-off rules earned zero public earliness and each made 144 wrong commits in the matched-prefix stress set. The V7 default displays at completion. The optional application prefetch mode may retrieve products earlier and reuse counted results after a correction.

~~~sh
python scripts/fetch_official_kit.py
python run_all.py
python scripts/benchmark_v7.py
python official_kit/evaluate.py --agent submission_v7.py
~~~

[Benchmark report](outputs/v7/REPORT.md) · [Architecture](submission/v7/ARCHITECTURE.md) · [Submission materials](submission/v7/) · [Human validation collection](human_validation/INSTRUCTIONS.md)

V6 remains available on archive/v6. The exposed test suite informed the parser changes. Human validation is pending.
