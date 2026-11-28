"""Write current documentation from the completed v4 benchmark."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/'outputs/v4/benchmark.json').read_text());m=s['official']['confirmed'];d=s['diagnostics']
cal=json.loads((ROOT/'outputs/v4/calibration_report.json').read_text())
tests=json.loads((ROOT/'experiments/v4/release_freeze.json').read_text())['unit_tests_passed']
readme=f'''# AgentX - requirement-confirmed streaming commerce

Word-by-word shopping interpretation, counted retrieval, explainable candidate
ranking, and explicit shopper confirmation before early display.

## Current measured results

| Set / policy | Correct final responses | Wrong early displays | Mean words early |
|---|---:|---:|---:|
| Official public dev, default confirmed mode | 300/300 | {m['wrong_commits']} | {m['early_words']:.2f} |
| Original generated stress, no confirmation | 1040/1040 | {d['original_delayed_correction_stress']['wrong_commits']} | {d['original_delayed_correction_stress']['early_words']:.2f} |
| Synthetic explicit confirmation, unchanged intent | 200/200 | {d['confirmation_respected']['wrong_commits']} | {d['confirmation_respected']['early_words']:.2f} |
| Synthetic changes after confirmation | 200/200 final answers | {d['post_confirmation_change']['wrong_commits']} | {d['post_confirmation_change']['early_words']:.2f} |

The official score is **{m['score']:.2f} vs baseline {s['official']['baseline']['score']:.2f}**. The default earns
zero official earliness because the public requests contain no explicit confirmation
phrases. The four-word confirmation result is a separate protocol diagnostic,
not an improvement to ordinary-request leaderboard earliness.

The post-confirmation failures are important: if a shopper changes declared-final
requirements, an earlier display can become wrong. The agent flags the invalidated
revision and rechecks the final answer; the official evaluator still counts the
earlier error. This project does not guarantee correctness under arbitrary futures.

**Human-written validation: 0 collected requests.** A local collection form and
author-disjoint split instructions are ready. They are preparation, not human
validation results. Previous model-authored sets are now exposed regression data.

## Run

```sh
python scripts/fetch_official_kit.py
python run_all.py
python scripts/inspect_request.py --text "Strydo green Drift running shoes size 7 under 8000 confirm these requirements thank you very much"
```

Python 3.9+, standard library for runtime, tests and evaluation. Organizer data are
downloaded and hash-verified separately; inference is offline. **{tests} tests pass.**

## What changed in v4

- Fixed seven public-dev failures with general language rules: preferred synonym
  readings before price, correction-aware model scope, and wristwatch aliases.
  No request IDs or target product IDs were added to runtime rules.
- Ranking reports semantic preference, explicit price preference, raw match count
  and unresolved top ties. Genuine ties still require clarification unless the
  shopper explicitly allows a choice or requests cheapest/highest price.
- Confirmation binds to the current requirement revision. Stale, ambiguous,
  unsupported, negated, quoted and question-form confirmations are rejected.
- Calibration is tied to the exact runtime fingerprint and fails closed when stale.
- Added a private, human-only request collection workflow with label review and
  author-disjoint sealed splits. No model writes participant requests.

## Confirmation interaction

Default `AGENTX_POLICY=confirmed` prefetches and prepares candidates. A shopper can
confirm the current requirements with `confirm these requirements`, `confirm my
requirements`, `confirm my filters`, or the selection variants documented in
agentx/confirmation.py. A real app may call `agent.confirm(requirement_revision)`
after the shopper explicitly confirms the displayed filters. Never auto-confirm.

Confirmation is authorization to act on the current requirements, not a calibrated
probability or a prediction that no later change will arrive. The system only
releases a unique, semantically supported candidate and continues observing.

`AGENTX_POLICY=conservative` retains the statistical error-bound gate; no fitted bin
currently passes its 1% upper-error limit. `heuristic` remains an unsafe experimental
comparison. `safe` and `finish_only` wait for completion.

## Human validation

```sh
python scripts/human_collection.py
```

Open http://127.0.0.1:8766/ and follow
[the collection instructions](human_validation/INSTRUCTIONS.md). Data stay in
`human_private/`, excluded from Git. Have a second person review labels, split
whole authors into cohorts, freeze the implementation, then open the sealed set.
Authorship is self-reported; no automatic certification is claimed.

## Evidence and limitations

The complete official run, policy comparisons, latency, stress results and source
hashes are in [outputs/v4/benchmark.json](outputs/v4/benchmark.json).
[EVALUATION.md](EVALUATION.md) distinguishes public development, exposed regression,
synthetic protocol tests and pending human validation. [CONFIDENCE.md](CONFIDENCE.md)
explains probabilities, bounds and confirmation authority.

The separately authored model sets remain 51/60 and 56/60 in current regression
runs. They were independent of v3 implementation at authoring time, not human
authored, and are no longer unseen. There is no new hidden-set performance claim.

The parser has finite language coverage. Prefix re-parsing and fetched-category
scans target the 1,074-product kit. Larger stores need indexed retrieval and fresh
evaluation. No model API fee or GPU is needed; ordinary CPU hosting still costs.

Development used AI assistance. All measured failures remain available, and no
subjective competition score is used as a validation credential.
'''
(ROOT/'README.md').write_text(readme,encoding='utf8')
evaluation=f'''# v4 evaluation and reproduction

The official evaluate.py, search.py and catalogue remain unchanged. All 300 public
development requests were rerun. Default confirmed mode: 300/300 final answers,
{m['wrong_commits']} wrong early displays, {m['early_words']:.2f} words early,
score {m['score']:.4f}, searches/request {m['searches']:.4f}.
The official baseline scores {s['official']['baseline']['score']:.2f}.

The seven v3 failures were five preferred-synonym alternatives, one stale category
word misread as a model after a correction, and an absent wristwatch alias.
See docs/RANKING.md. Public dev influenced these repairs; 300/300 is development
evidence, not an untouched hidden-test estimate.

## Early-display scope

The original 1,040 generated cases contain 480 late corrections, 480 controls and
80 ambiguities. v3's heuristic made 400 wrong displays. The v4 confirmed policy
makes {d['original_delayed_correction_stress']['wrong_commits']} on this set and earns zero earliness there.
No shopper confirmation was supplied in those requests.

In 200 separately generated confirmation-protocol cases, unchanged intent gives
{d['confirmation_respected']['accuracy']:.0%} final accuracy,
{d['confirmation_respected']['wrong_commits']} wrong displays and
{d['confirmation_respected']['early_words']:.2f} words of mean earliness.
In 200 requests changed after confirmation, final accuracy is
{d['post_confirmation_change']['accuracy']:.0%}, but there are
{d['post_confirmation_change']['wrong_commits']} wrong earlier displays. The invalidated confirmation is flagged;
the original penalty cannot be erased. These sets must be reported separately.

This is a changed interaction contract, not a solution for unknown arbitrary
continuations or ordinary-request early commitment. The default official-dev
earliness remains zero.

## Human and previous model-authored validation

Zero human-written requests have been collected. The collection form, private
storage, label-review requirements and author-disjoint split tool are ready.
The seven transport/validation tests use synthetic fixtures and are not human data.

The open 40-case model set and earlier 60-case A/B sets are exposed regression
data. Their new runs are labelled accordingly. Historical v3 sealed results and
hashes remain unchanged; they do not validate v4 as an unseen implementation.
No independent human or organizer hidden test has been run for v4.

## Reproduce

```sh
python run_all.py
python scripts/benchmark_v4.py
```

The v4 release freeze records the exact runtime, fitted model and benchmark hash.
The benchmark includes every official request, baseline and policy comparison,
separate stress/confirmation diagnostics and per-request logs. Human data remain
private and cannot be silently introduced as training or claimed as collected.
'''
(ROOT/'EVALUATION.md').write_text(evaluation,encoding='utf8')
confidence=f'''# Confidence, ranking and authority in v4

Three different concepts are labelled separately:

1. Lexical confidence describes supported language/vocabulary matches.
2. Candidate calibration estimates empirical correctness in an observed risk bin.
3. Explicit shopper confirmation authorizes release of the current requirements.
   It is not a probability claim and does not assert that future changes are impossible.

The statistical policy bins opportunities by closing-frame family, lexical band
and prior correction, counting at most one eligible opportunity per request/bin.
It requires support >=30 and a 95% one-sided Wilson upper error bound <=1%.
No current bin passes. Unknown/thin bins wait. The model also carries an exact
runtime fingerprint; changed parsing/ranking invalidates stale calibration.

The v4 development-validation candidate Brier score is
{cal['metrics']['calibrated_candidate_probability']['brier']:.4f} and 10-bin ECE is
{cal['metrics']['calibrated_candidate_probability']['ece_10_bins']:.4f}, over
{cal['validation_candidate_observations']} opportunities. These are development
measurements with correlated templates, not a hidden-traffic error guarantee.
The prior v3 independent calibration sample had only three opportunities; it is
historical evidence, not new v4 probability validation.

Confirmed mode uses explicit requirements confirmation instead of pretending
these risk probabilities justify release. The requirement revision must still be
current, a unique semantically preferred candidate must exist, and unsupported,
conflicting or unfinished requirements block release. The trace reports
release_basis, requirement_revision, confirmation_requested and invalidation.

For ordinary traffic without confirmation, the agent continues preparation and
waits. If requirements change after a confirmed early display, the agent marks
the earlier confirmation invalid and rechecks completion; the official evaluator
still counts a wrong earlier display. This residual is measured, not hidden.
'''
(ROOT/'CONFIDENCE.md').write_text(confidence,encoding='utf8')
print('Updated v4 README, evaluation and confidence reports from benchmark evidence.')
