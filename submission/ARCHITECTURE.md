# AgentX v4 - Architecture

## Pipeline

Words -> normalized prefix -> correction-aware constraints -> counted retrieval
-> semantic ranking -> current requirement revision -> explicit shopper
confirmation -> early release -> continue reading -> full-request check.

## Interpretation and retrieval

Initialization builds attribute and model vocabularies, then discards product
rows. The runtime never reads development labels. A counted category prefetch
supports local filtering; a changed category can use a reserved completion
query. Full fetched sets prevent top-k truncation from masquerading as uniqueness.
Runtime supports number phrases, selected Hindi/Devanagari forms, bounds,
exclusions, model names, and correction supersession.

## Ranking

A preferred colour reading such as navy in navy blue outranks a cheaper blue
alternative. Generic category families do not manufacture an arbitrary category
preference. Explicit cheapest/highest-price requests can order supported rows.
Product ID stabilizes order only. Genuine top-tier ties require clarification
unless the shopper explicitly permits a choice. Model interpretation is scoped
after category replacements so old category words cannot become new model names.

## Confirmation authority

The default confirmed mode requires enough understood evidence, one supported
candidate, no unresolved cue/conflict, and a confirmation of the current
requirement revision. Negated, quoted, question-form, ambiguous and stale
confirmations are rejected. Apps may call confirm(revision) only after an actual
shopper action; the text-only interface also accepts documented affirmative
confirmation phrases. Confirmation is not a candidate probability claim.

## Continued observation

The agent keeps reading after release. Changed constraints invalidate the
earlier confirmation and completion rechecks all observed words. The official
scorer still penalizes a wrong earlier display. This residual is measured in
the post-confirmation-change diagnostic rather than claimed away.

## Statistical alternative and provenance

The conservative statistical mode requires support >=30 and a 95% one-sided
Wilson upper error bound <=1%; no fitted cell currently passes. Runtime/model
fingerprints prevent stale calibration from authorizing release after code
changes. Human collection is prepared but has zero records. Previous model
sets are exposed regression data, not new human or hidden validation.

## Evidence and scale

107 tests pass. Official dev: 300/300 final answers, zero wrong displays,
zero ordinary-request earliness. Explicit synthetic confirmations: four words
early with unchanged intent. A 200-case changed-after-confirmation set exposes
200 wrong earlier displays. The 1,074-row kit uses fetched-category scans;
larger catalogues require indexed search/count APIs and new measurements.