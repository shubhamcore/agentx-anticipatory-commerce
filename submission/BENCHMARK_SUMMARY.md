# Evaluation evidence and limits

## Official public development set

Final calibrated policy: 293/300 final answers, zero wrong early displays, zero
earliness, evaluator score approximately 39.06 versus baseline 20.00. The seven
non-answers count against official accuracy; abstention is not silently counted
as a correct final product. Public dev was used in development.

## Broader and independently authored tests

Generated open development stress: 1,040 requests including 480 late corrections,
480 positive controls and 80 ambiguities. The early heuristic made 400 wrong
displays. The calibrated policy makes none because no risk bin permits release.
An independently authored open 40-case set was used to repair language/model
and ambiguity handling; it is development evidence, not an untouched test.

Sealed A, initial policy: 51/60 responses, 37/46 answerable requests, 14/14
required abstentions, two wrong early displays, zero successful earliness.
Different sealed B, calibrated policy: 56/60 responses, 42/46 answerable, 14/14
required abstentions, zero wrong displays, zero earliness. A/B accuracies are not
a causal before/after comparison. Neither set was used to tune the parser or
fit calibration. The author was a separate model agent, not a human.

## Confidence measurements

Calibration-development validation: 171 candidate observations. Raw lexical
confidence treated as probability had Brier 0.399 and ECE 0.391; the fitted
candidate probabilities had Brier 0.251 and ECE 0.061. Independent B has only
three matched candidate opportunities: calibrated Brier 0.250, ECE 0.500.
This small sample and distribution shift do not establish general calibration.

## Unresolved requirement

The public-dev early heuristic earned positive earliness, but did not withstand
broader delayed-correction testing. The calibrated default waits. There is no
validated policy in this pack that simultaneously demonstrates robust positive
earliness and zero delayed-correction errors across these tests. The identical
prefix/different continuation limitation is documented in CONFIDENCE.md.

## Reproduce and inspect

Run python run_all.py for 83 tests, the freeze audit and official dev evaluation.
Run python scripts/v3_stress.py --data validation/sealed_b.jsonl --out reproduced_b
to replay the now-published independent test. Original one-shot results,
counterexamples, calibration inputs and source/data hashes are included.
Hidden competition performance remains unknown.