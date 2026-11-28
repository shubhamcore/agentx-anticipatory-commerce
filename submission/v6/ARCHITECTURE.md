# AgentX V6 architecture

## Stream interpretation

The official harness passes only the next word to observe(). The parser revises category, size, brand, colour and price constraints over the observed prefix. V6 recognizes short measured-size clauses and tracks explicit title-model exclusions alongside the positive model requirement. Model terms before a category replacement are discarded.

## Reversible preparation

The optional prepare_early=True mode uses one counted search for a confident single category. The cached category results remain available when the shopper changes size or rejects a model. A category change requires another counted search. The competition entry defaults to deferred search after the public benchmark measured one more lookup with prefetch.

## Product release

The runtime checks the complete request for conflicts and unsupported requirements. It filters counted results by positive requirements and model exclusions, then applies semantic ranking. Unresolved cases can abstain. For the official interface finish() is the sole release point.

## Policy evidence

The same “that is all” prefix can precede different targets or a required abstention. Releasing on that phrase caused 144 wrong displays across 192 synthetic requests. The default and reversible prefetch both had zero. Public dev reached 300/300, zero wrong commits, zero earliness and a score of 40.00. The separate model-authored late-constraint regression subset reached 6/6 after repair.
