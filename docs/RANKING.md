# Explainable candidate ranking

All ranking operates on rows returned by counted searches. It cannot override a
hard exclusion, required size, brand, price bound or model-name constraint.

Semantic preference comes first. For example, “navy blue” can preserve navy and
blue as recall-safe alternatives while preferring navy. A cheaper blue product
must not displace an available navy match. “Tan” likewise prefers an exact tan
value when the catalogue supports it. The ranker reports matched preferred slots.

Only after semantic support does an explicit price preference such as “cheapest”
or “highest price” order eligible products. Product ID stabilizes display order;
it does not authorize choosing among otherwise unresolved products. True ties
require clarification unless the shopper explicitly permits a choice or price rule.

The final_ranking record reports raw matches, top semantic tie count, explicit
price preference and the selection explanation. Prefix traces separately report
raw retrieved candidates and the semantic frontier used for proposals.

The seven official-dev repairs are generic:

- Five no-answer cases had a unique preferred synonym reading despite a wider
  recall-safe set. Selecting the semantic frontier fixes those without arbitrary
  catalogue-row or product-ID tie-breaking.
- After a category replacement, obsolete category words must not be reinterpreted
  as a model of the new category. Model extraction starts after that correction.
- “Wristwatch” and “wristwatches” map to the catalogue's watch category.

These changes restore 300/300 public-dev final answers, while the unit tests
retain genuine tie, unsupported-attribute and ambiguity abstention cases. Public
development success is not proof of ranking correctness on unseen human language.
