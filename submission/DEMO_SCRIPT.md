# Three-minute demo narration

Generated replay of actual agent traces, with built-in synthesized narration. The video is exactly 180 seconds.

## 0:00-0:22 | Prepare, confirm, then display

AgentX interprets shopping requests word by word. Version four fixes all seven public development errors, improves semantic ranking, and adds explicit shopper confirmation before early display. It prepares candidates before confirmation, then checks the current requirement revision. Confirmation is permission to act on present requirements. It is not a prediction that the shopper will never change their mind.

## 0:22-0:46 | A counted, explainable pipeline

The pipeline normalizes each prefix, applies corrections, retrieves through counted tools, and ranks supported candidates. Preferred colour meanings come before price ordering. Genuine ties require clarification unless the shopper allows a choice. The statistical alternative remains cautious: no calibrated risk bin currently satisfies its one percent upper error limit. Runtime fingerprints reject stale calibration after code changes.

## 0:46-1:08 | Explicit confirmation earns early display

This is a replay of actual Python agent output. A unique product is prepared while the shopper gives brand, model, colour, size and budget. The agent waits until the shopper explicitly confirms these requirements. It then releases the prepared product before the final thank you words arrive. The reason is shopper authorization, not a claimed one hundred percent confidence probability.

## 1:08-1:30 | A later change still invalidates display

The next trace intentionally changes size after confirming. The earlier display becomes wrong under the official evaluator even though the final answer recovers. The agent flags the invalidated confirmation and checks completion. This is a real boundary of the interaction contract. A confirmation phrase cannot make arbitrary later corrections safe, and the benchmark reports those failures separately.

## 1:30-1:51 | Ambiguous requests still need clarification

This request leaves multiple supported products. The agent asks for clarification instead of treating catalogue order as evidence. Product identifiers stabilize ordering only. Explicit lowest price can resolve price preference, while a precise colour reading can outrank a cheaper synonym alternative. The trace explains which requirement or ambiguity prevents release.

## 1:51-2:13 | Complete official public-dev results

The unchanged official benchmark now gives three hundred correct final answers out of three hundred, with zero wrong early displays. The default score is thirty nine point nine nine versus baseline twenty. Ordinary public requests contain no explicit confirmation, so default official earliness remains zero. One hundred seven tests pass. These are public development results, not an unseen hidden set.

## 2:13-2:35 | Protocol gains and honest limits

Two hundred synthetic requests with unchanged confirmed requirements earn four words early and zero wrong displays. Two hundred changed after confirmation produce two hundred wrong earlier displays, although final answers recover. The original one thousand forty case stress set produces no wrong displays with the default policy. Human collection tools are ready, but no human written requests have been collected yet.

## 2:35-3:00 | Reproduce and collect real validation

The repository includes source and benchmark hashes, all request outputs, a local human collection form, author disjoint split instructions, and submission documents. Earlier model authored tests are exposed regression data. Their results remain fifty one and fifty six out of sixty. Run the scripts, inspect failures, and collect real human validation before claiming broader robustness. Hidden performance and shortlisting remain unknown.
