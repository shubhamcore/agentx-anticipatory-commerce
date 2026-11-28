## 0s  When can a shopping agent answer?

Imagine asking for size seven shoes and changing to size eight at the end. An early display of size seven still costs points, even if the final result shows size eight. We tested whether waiting for a polite closing phrase, explicit confirmation, or a measured risk threshold could justify an earlier answer.

## 30s  One stream, one counted search

This is a trace from the submitted Python agent. It reads the product description, size and price as they arrive. The words if you have it could be followed by a thank you or a new requirement. Here the shopper changes size. At completion the agent sends one counted search and ranks products against the corrected requirements.

## 60s  Testing identical prefixes

We generated paired requests with the same prefix and different endings. Training, selection and final evaluation used different product families. This deliberately stresses delayed corrections. The synthetic mix tells us what can go wrong. It does not tell us how often real shoppers change their minds.

## 90s  Which policies survived?

The closing rule and confirmation policy both showed products that later words invalidated. We also fitted error estimates to the first eligible candidate and weighed anticipated reward against the official wrong display penalty. Both the statistical policy and the stricter hybrid waited. We selected safe completion and deferred retrieval until the filters were complete.

## 120s  The official evaluator

On all three hundred official development requests, version five answers correctly every time. The score improves slightly because one wasted search disappears across the full run. There is no earliness gain. Results are published by category, including corrections, late constraints and Hindi English requests.

## 150s  Reproduce the result

The repository includes the official output for every public request, policy selection evidence, tests and reproduction commands. The evaluator and catalogue are hash checked. The public development score is forty. Hidden competition performance remains unknown, and useful safe anticipation on ordinary requests is still the open engineering problem.