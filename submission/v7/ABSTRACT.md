# AgentX V7 | Accurate choices as requirements change

A shopping request can change after the shopper has narrowed it to one product. AgentX V7 reads the stream word by word, tracks explicit revisions and handles late sizes, price ranges and model exclusions. Its title vocabulary distinguishes product models from category aliases and recognizes short model names where a catalogue title includes a category suffix.

We tested three early-display rules based on a single counted-search match, stable constraints and a sign-off. Matched-prefix tests showed that a shopper can still revise the requirements after these gates open. The competition entry displays at the evaluator's completion event. An optional application mode fetches a category earlier and can reuse the results after a revision. Both modes check the completed constraints before displaying.

On the unchanged official public development set, V7 answers 300 out of 300 requests correctly with zero wrong commits, one counted search per request and a score of 40.00. It earns zero official earliness. The known model-authored failures were used to diagnose and test the general parser changes. Human-written validation remains pending.

The runtime uses Python's standard library and the organizer's counted search tool. The submission includes the data split and input provenance, request-level official results, experimental results and verification commands.
