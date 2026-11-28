"""Check V6 source and independent official evaluator outputs."""
import hashlib
import json
from math import isclose

from benchmark_v6 import OUT, ROOT, read
import evaluate

report = json.loads((OUT / "comparison.json").read_text(encoding="utf8"))
for name, expected in report["source_sha256"].items():
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected:
        raise SystemExit("Benchmark source mismatch: " + name)

official_rows = read(OUT / "official_cli.jsonl")
public_requests = read(ROOT / "official_kit/dev.jsonl")
if official_rows != read(OUT / "v6_public.jsonl") or [r["id"] for r in official_rows] != [r["id"] for r in public_requests]:
    raise SystemExit("Independent evaluator outputs must match all 300 public requests")

actual = evaluate.summarise(official_rows)
expected = report["public_dev"]["v6"]
for name, value in actual.items():
    if isinstance(value, float):
        same = isclose(value, expected[name], abs_tol=1e-12)
    else:
        same = value == expected[name]
    if not same:
        raise SystemExit("Public metric mismatch: " + name)
if actual["accuracy"] < report["public_dev"]["v5"]["accuracy"] or actual["wrong_commits"]:
    raise SystemExit("Accuracy or release safety regression")
print("Verified V6 source hashes and complete official evaluation.")
