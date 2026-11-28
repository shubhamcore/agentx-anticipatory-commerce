# AgentX - streaming commerce with auditable commit decisions

An experimental text shopping agent with counted retrieval, corrections,
title/model constraints, explicit abstention, and measured early-commit risk.

**Current status:** the calibrated policy rejects every observed early-release
bin at a 1% error-bound limit. It therefore waits until completion. The early
heuristic earns earliness on public dev, but fails delayed-correction stress
tests. This repository documents that unresolved trade-off; it does not claim
to have solved zero-risk anticipation or to have passed the organizer's hidden set.

## Evidence, including failures

| Evaluation | Correct responses | Wrong early displays | Notes |
|---|---:|---:|---|
| Final official public dev | 293/300 | 0 | Strict ambiguity handling abstains instead of arbitrary tie-breaking |
| Generated development stress | 1040/1040 | 0 calibrated / 400 initial heuristic | 480 late corrections, 480 controls, 80 ambiguities |
| Independent author's open development set | 40/40 after repairs | 0 calibrated / 3 heuristic | Was used for parser development |
| Sealed A, before calibration | 51/60 | 2 | 37/46 answerable; 14/14 required abstentions |
| Sealed B, final calibrated policy | 56/60 | 0 | 42/46 answerable; 14/14 required abstentions; zero earliness |

The sealed sets were written by a separate model agent that could see only the
catalogue/interface, not the implementation. They are **not human-authored** and
are not the competition's hidden dataset. A and B differ, so their accuracies
are not a causal before/after comparison. The parser was not tuned after either
sealed result. Exact utterance overlaps between the authoring sets and public
dev are zero. Tests are published now and cannot be called unseen in future work.

An initial closing-frame policy earned 0.22 words/request on public dev, with
zero wrong commits there. The broader stress suite then found 400 wrong displays.
Those failures are retained, not averaged away. See [EVALUATION.md](EVALUATION.md).

## Quick start

```sh
python scripts/fetch_official_kit.py
python run_all.py
python scripts/inspect_request.py --text "Strydo green Drift running shoes size 7 under 8000 if you have it actually size 8"
```

Python 3.9+; standard library only for inference, tests and evaluation. The public
organizer kit is downloaded and hash-verified during setup, then inference is
offline. Organizer data/code are excluded from this repository and retain their
original ownership. If downloading fails, put the official five files in
`official_kit/` using the link in [NOTICE.md](NOTICE.md).

## How decisions work

1. Initialization builds attribute/model vocabularies from the catalogue and
   discards product rows. No development requests or targets are loaded at runtime.
2. Words update filters; corrections supersede old readings. Searches go through
   the counted tool. Only fetched rows are filtered locally.
3. Early-release prerequisites require one retrieved candidate, enough evidence,
   no unresolved ambiguity/cue, and a recognised closing frame.
4. A request-level empirical calibrator estimates candidate correctness separately
   from lexical confidence. Low support, unknown bins, or an error bound above
   the configured limit produce WAIT with explicit reason codes.
5. Completion checks all observed constraints, including title/model. Ambiguous,
   unsupported and no-match requests can abstain. An early display cannot be
   erased from the official evaluator, even if a later final answer recovers.

`confidence` in observe output remains a lexical score. The trace separately
reports `candidate_confidence`, training support, a 95% one-sided Wilson error
bound, every gate, and the commit/wait reasons. The bound assumes representative
independent requests; correlated templates do not establish a hidden-traffic guarantee.

## Policies

- `AGENTX_POLICY=conservative` (default): uses the calibration bound, fails closed.
- `AGENTX_POLICY=heuristic`: bypasses that risk gate; earns early points but has
  documented delayed-correction failures. Experimental comparison only.
- `AGENTX_POLICY=safe`: prepares internally and releases at completion.
- `AGENTX_POLICY=finish_only`: performs retrieval at completion.

PowerShell: `$env:AGENTX_POLICY='heuristic'`. Bash: prefix the command with
`AGENTX_POLICY=heuristic`. Search budget defaults to three; a completion call is reserved.

## Calibration and limits

On 171 development-validation candidate opportunities, Brier score improved from
0.399 to 0.251 and 10-bin ECE from 0.391 to 0.061. On the tiny independent B cohort
of three eligible opportunities, calibrated Brier was 0.250 and ECE 0.500; that is
not evidence of reliable probability calibration under broad distribution shift.
No trained bin met the 1% upper-error limit, so there are no calibrated early commits.

Two requests can share a prefix and later name different products. A policy that
commits at that shared prefix cannot be right for both. This limitation cannot
be removed by a longer settling delay. See [CONFIDENCE.md](CONFIDENCE.md).

The parser has finite language coverage and final accuracy is not guaranteed.
Prefix re-parsing and fetched-category scans target the 1,074-product kit; larger
stores need indexed search/count APIs and fresh evaluation. No API fees or GPU
are required, but ordinary CPU hosting still costs money.

## Repository map

`submission_agent.py` is the official entry point; `agentx/` contains the parser,
retrieval/lifecycle and calibration; `models/` contains fitted counts only;
`tests/` has 83 tests; `validation/` contains independently authored cases;
`outputs/` retains the measured successes and failures; `experiments/v3/` records
freezes and the pre-calibration checkpoint. `demo.html` replays real inference traces.

Development used AI assistance. The independent test author was also a model
agent, blind to the implementation. The team should be able to explain and
defend the code and its limitations. No subjective 100-point rating is used as
a validation credential.
