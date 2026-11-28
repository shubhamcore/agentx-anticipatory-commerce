# Collect real human requests

Current human-written validation count: **zero**. This form and its instructions
are preparation, not validation evidence. No generated examples are counted as human.

## Start locally

1. Run `python scripts/fetch_official_kit.py` if needed.
2. Run `python scripts/human_collection.py`.
3. Open http://127.0.0.1:8766/ on that machine. Requests save to
   `human_private/submissions.jsonl`, which is excluded from Git.

## Participants

Use a pseudonym and write requests yourself without AI generation, rewriting,
autocomplete assistance or copying the repository's test wording. Browse product
facts, but do not inspect the parser, predictions or test answers. Do not include
names, contact details or other personal information in the request.

Select the eventual intended product or all acceptable alternatives. For a
genuinely unresolved choice or unsupported requirement, select the clarification
outcome. Include natural ordinary requests, mid/late corrections, multiple-match
preferences, ambiguity and optional Hindi-English wording. Do not force every
request into a template.

For the optional confirmation interaction, the shopper confirms the current
requirements with phrases such as “confirm these requirements” or by confirming
the current revision in an app. This authorizes early display; it is not a
prediction that the shopper will never change their mind. Include a separate
group that changes requirements after confirming, and keep those results visible.

## Coordinator protocol

- Aim initially for at least 60 requests from at least 3 people; 5 or more authors
  and a larger sample give more useful coverage. Have different people author
  development and sealed-test requests to reduce style leakage.
- Have a second person read each request and verify the target/acceptable set or
  abstention label against the catalogue. Only then set `label_reviewed: true`.
  Keep disagreements and corrections in an audit trail.
- Assign whole authors to development, calibration-validation and sealed-test
  cohorts before using any results. Never move failed sealed cases into training
  while retaining a claim that the same set is unseen.
- Use `scripts/split_human_dataset.py` to create hash-bound files. Freeze the
  runtime and calibration model before opening the sealed file. The existing
  `evaluate_human.py` records the correct human provenance and keeps results private.
- Report author counts, self-reported/no-AI provenance, label review, denominator,
  answerable accuracy, abstention accuracy, wrong displays and earliness separately.
- Keep all rows private unless the author consented and the coordinator checked
  that no personal information is present. Nothing is automatically uploaded.

Sixty requests are useful diagnostics, not proof of a 1% error guarantee. Even
with independent representative observations, a one-sided 95% zero-error
binomial bound needs at least 299 eligible decisions to fall below 1%; correlation
or distribution shift weakens the inference. Do not inflate the sample by treating
every word of one request as an independent observation.

## Coordinator commands

After a second person has reviewed labels, replace the example author IDs with
the assigned participants. Assign authors before inspecting agent results.

```sh
python scripts/split_human_dataset.py --input human_private/submissions.jsonl --sealed-authors participant_c --validation-authors participant_b
python scripts/evaluate_human.py freeze --data human_private/split/sealed_test.jsonl
python scripts/evaluate_human.py evaluate --data human_private/split/sealed_test.jsonl
```

The freeze hashes source, model, policy and data without parsing request contents.
The one-shot evaluator refuses changed hashes and existing result files. Outputs
stay in `human_private/evaluation/`. Do not reuse the historical model-author
evaluation script for new human evidence. The coordinator must still verify author
independence, label review and freeze timing; file hashes alone cannot prove them.
