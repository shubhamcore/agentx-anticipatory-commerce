# AgentX V5 architecture

## A word arrives

The official harness passes one word to observe(). The parser normalizes English and supported Hindi-English expressions, tracks corrections and superseded values, and returns the current filters. The competition class has no online release action. Each request resets its words, constraints and search cache.

## The shopper finishes

Unresolved choices and unsupported mandatory requirements trigger abstention. Otherwise the agent sends the official counted tool one query using hard singleton constraints and price bounds. Ambiguous aliases stay out of exact query filters so a cheaper near-match cannot displace the intended colour by being the only row returned. Candidate matching and semantic ranking run on the returned rows. Repeated finish() calls reuse the answer.

## Experimental decision

For each training request, a rule identifies the first eligible prefix using candidate uniqueness, lexical evidence, a closing phrase and absence of open corrections. Once the request is complete, its label supplies the outcome for that earlier decision. Each phrase family and correction state receives a smoothed candidate-error estimate and an estimated reward for an early correct display. The hybrid also requires sufficient support and a one-sided error bound. The experimental policies stay in the offline experiment script.

## Release evidence

Selection used 192 synthetic requests across 24 product families. A separate 24-family holdout and the official development data were evaluated after policy selection. The official runtime receives no continuation, target, development ID lookup or calibration-test file. Public score 40.0000, 300/300 correct, zero wrong commits and zero words early. The frozen V4 implementation remains available for comparison and for its explicit confirmation interaction.
