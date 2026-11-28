# AgentX V7 architecture

## Streaming interpretation

The official harness passes one word to observe(). V7 re-evaluates the observed constraints as new words arrive. Explicit revision phrases replace older values. Price ranges set bounds. An incidental word such as read or back cannot become a colour solely through fuzzy matching. Title model vocabulary helps distinguish a model from a competing category reading.

## Reversible retrieval and release

In optional application prefetch mode, one counted category lookup prepares rows before the shopper finishes. The runtime can reuse those rows for later constraints or search again after a category change. In competition mode, retrieval is deferred until finish(). The agent checks ambiguity, applies positive and negative constraints, and ranks the eligible returned rows before choosing or abstaining.

## Early release audit

The offline benchmark simulates three rules from prefixes captured after counted retrieval. A product that appears uniquely eligible can change after two stable words, four stable words or a sign-off. Paired continuations show the same prefix with a different final requirement or an explicit abstention. V7 uses finish() as the release event.

## Measured outcome

The unchanged evaluator awarded 40.00 on public development with 300 correct final answers, zero wrong commits and zero average words early. Historical and model-authored data are tracked separately. The results describe public and synthetic evaluation. Hidden competition results and human-written validation remain pending.
