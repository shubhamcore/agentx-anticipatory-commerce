# Evaluation protocol and reproducibility

The work proceeded in order:

1. A closing-frame heuristic achieved positive public-dev earliness. Its original
   24 delayed-size-correction cases did not trigger those frames.
2. 1,040 new development stress cases exposed 400 wrong early displays and 80
   ambiguity errors. A separately authored 40-case open set exposed further
   correction, model-name and unsupported-request problems. Parser repairs used
   those open development cases, not either sealed set.
3. Runtime source was frozen before opening independent A. It scored 51/60,
   with two wrong early displays and no successful earliness. Failures were retained.
4. Risk calibration used only generated development, the open 40 cases, and a
   deterministic 180-request public-dev subset. A request-level 998/262 split
   supplied training and calibration validation. A new source/model freeze then
   preceded independent B: 56/60, zero wrong early displays, zero earliness.

The linguistic parser/model vocabulary hashes are unchanged between A and B.
The commit policy gained the calibration gate and fitted development counts.
No sealed request or label was used to fit those counts. See outputs/protocol_audit.json.

Both sealed sets have 46 answerable cases and 14 required abstentions, but the
requests differ. Answerable accuracy is 37/46 on initial A and 42/46 on final B.
Those are separate measurements, not proof of a causal accuracy improvement.

Author provenance: a separate model agent with catalogue/interface access only.
The cases are independently authored relative to the implementation, not human
authored. Exact utterance overlaps among all three authored sets and public dev
are zero. Shared catalogue values and conceptual overlap remain. All results are
local evidence; organizer hidden performance is unknown.

## Commands

```sh
python scripts/fetch_official_kit.py
python -m unittest discover -s tests -q
python scripts/audit_protocol.py
python official_kit/evaluate.py --agent submission_agent.py --log outputs/reproduced_public_dev.jsonl
python scripts/v3_stress.py --data validation/sealed_b.jsonl --out reproduced_independent_b
python scripts/v3_stress.py --out reproduced_generated
```

The last two commands reproduce already-exposed evaluation data. They do not
create new unseen tests. One-shot freeze scripts refuse to overwrite original
results. The initial pre-calibration source checkpoint is retained separately.

The official dev reference baseline scores 20.00. The final calibrated policy
scores approximately 39.06, with 293/300 correct final answers and no early points.
Final abstention is counted as incorrect by the official evaluator when it expects
a target; it is scored as correct only in separately labelled ambiguity tests.

Do not merge answerable accuracy, abstention accuracy, and early-display error
into one favourable headline. Their denominators and roles differ.
