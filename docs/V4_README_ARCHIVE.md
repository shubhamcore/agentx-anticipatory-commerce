# AgentX - requirement-confirmed streaming commerce

Word-by-word shopping interpretation, counted retrieval, explainable candidate
ranking, and explicit shopper confirmation before early display.

## Current measured results

| Set / policy | Correct final responses | Wrong early displays | Mean words early |
|---|---:|---:|---:|
| Official public dev, default confirmed mode | 300/300 | 0 | 0.00 |
| Original generated stress, no confirmation | 1040/1040 | 0 | 0.00 |
| Synthetic explicit confirmation, unchanged intent | 200/200 | 0 | 4.00 |
| Synthetic changes after confirmation | 200/200 final answers | 200 | 0.00 |

The official score is **39.99 vs baseline 20.00**. The default earns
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
downloaded and hash-verified separately; inference is offline. **107 tests pass.**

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
