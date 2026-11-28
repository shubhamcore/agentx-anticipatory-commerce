# Evidence versions

Current v4 results are in `v4/benchmark.json` and the request-level files beside
it. `../experiments/v4/release_freeze.json` binds the runtime, model and benchmark
hashes. `v4_finalize_console.txt` records the calibration, 107 tests and full run.

Root-level v3 public, independent and calibration files are historical evidence.
They remain available so old claims and failures can be inspected. In particular,
`final_official_dev.jsonl` is the old 293/300 run; use
`v4/official_confirmed.jsonl` for the current 300/300 default run.

The old sealed model-authored sets are exposed regression data in v4. Human
validation remains pending with zero collected requests. Real participant data
and evaluation belong under ignored `human_private/`, not in this public folder.

`demo_traces.json` and `video_timing.json` describe the current generated actual
trace replay. Demonstration requests and synthetic tests are not human evidence.
