"""Verify the measured result against the unchanged official evaluator."""
import hashlib
import json
from math import isclose

from benchmark_v7 import OUT, ROOT, read
import evaluate

report = json.loads((OUT / "comparison.json").read_text(encoding="utf8"))
for name, expected in report["source_sha256"].items():
    if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
        raise SystemExit("Benchmark source mismatch: " + name)

rows = read(OUT / "official_cli.jsonl")
requests = read(ROOT / "official_kit/dev.jsonl")
if rows != read(OUT / "v7_public.jsonl") or [row["id"] for row in rows] != [case["id"] for case in requests]:
    raise SystemExit("Independent official evaluator records differ")
actual = evaluate.summarise(rows)
expected = report["public_dev"]["v7"]
for metric, value in actual.items():
    same = isclose(value, expected[metric], abs_tol=1e-12) if isinstance(value, float) else value == expected[metric]
    if not same:
        raise SystemExit("Public metric mismatch: " + metric)
if actual["wrong_commits"] or actual["accuracy"] < report["public_dev"]["v6"]["accuracy"]:
    raise SystemExit("Accuracy or release safety regressed")
print("Verified V7 source and both full official evaluator runs.")
