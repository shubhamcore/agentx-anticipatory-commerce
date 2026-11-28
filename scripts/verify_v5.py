"""Verify source selection, independent official CLI log and benchmark identities."""
import json
from collections import Counter
from v5_experiment import OUT, ROOT, fingerprint, read
import evaluate

selection = json.loads((OUT/"selection.json").read_text())
if selection["source"] != fingerprint() or selection["selected"] != "safe_completion":
    raise SystemExit("Release source or policy differs from the validation selection")
cli = read(OUT/"official_cli.jsonl")
paired = read(OUT/"official_v5.jsonl")
public = read(ROOT/"official_kit/dev.jsonl")
if cli != paired or [r["id"] for r in cli] != [r["id"] for r in public]:
    raise SystemExit("Official output differs from the complete paired experiment")
summary = evaluate.summarise(cli)
report = json.loads((OUT/"comparison.json").read_text())
if any(report["public_dev"]["v5"][k] != v for k,v in summary.items()):
    raise SystemExit("Published metrics disagree with official request-level data")
if summary["accuracy"] < report["public_dev"]["v4"]["accuracy"] or summary["wrong_commits"]:
    raise SystemExit("Release criteria failed")
print("Verified selected runtime, full official logs and published metrics.")
