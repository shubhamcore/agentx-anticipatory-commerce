# Confidence, ranking and authority in v4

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
0.2506 and 10-bin ECE is
0.0607, over
171 opportunities. These are development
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
