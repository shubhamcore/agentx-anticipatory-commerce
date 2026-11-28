# What confidence means

Lexical confidence describes how directly a value matched vocabulary or a
supported language form. It does not estimate the chance of a future correction.
The fitted candidate confidence is a separate empirical quantity.

The calibrator bins eligible early-release opportunities by closing-frame
family, lexical-confidence band, and whether a correction has already occurred.
Within a request, only the first eligible opportunity in a bin is counted.
Neither product ID nor request ID is used as a prediction feature.

For n observations with e errors, candidate correctness is smoothed as
`(n - e + 0.5) / (n + 1)`. Release requires at least 30 reference requests and
a 95% one-sided Wilson upper bound on error no greater than 0.01. Unknown or
thin bins wait. The lexical and candidate values remain separately labelled.

The fitted data contain no eligible bin passing that bound. This is a result,
not a missing model: the empirical data do not justify the early heuristic.
The repository therefore cannot claim that calibrated early commitment is solved.

## Why a particular prefix waits

Each trace has `stopping.checks` and `stopping.reason_codes`. Examples include
`unique_retrieved_candidate`, `no_conflicting_mentions`,
`no_open_correction_or_filter`, `recognized_closing_frame`,
`insufficient_calibration_support`, and `empirical_error_bound_too_high`.
The risk record includes its cell, request support, candidate probability,
95% error upper bound and acceptance limit. `finish()` reports a final answer,
no match, or a clarification reason.

On calibration validation (171 opportunities), raw-as-probability Brier/ECE are
0.399/0.391 and calibrated values are 0.251/0.061. On independent B there are
only three matched eligible opportunities; calibrated Brier/ECE are 0.250/0.500.
These different distributions and tiny independent sample do not support a
claim of general calibration reliability.

## Safety boundary

For any shared prefix P, requests `P + closing words` and `P + correction to a
different valid product` require different eventual answers. A policy seeing
only P has identical information in both cases. Any early choice can be wrong
on one continuation. Thresholds may control measured risk under a distribution;
they cannot remove arbitrary future uncertainty.
