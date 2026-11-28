"""Evaluate V6, optional reversible prefetch, and an unsafe text-closure control."""
import hashlib
import json

from v5_experiment import ROOT, make_cases, measure, partitions, read
from submission_v5 import Agent as V5
from submission_v6 import Agent as V6
from v3_stress import evaluate_cases
import v3_stress

OUT = ROOT / "outputs/v6"


class Prefetch(V6):
    def __init__(self, tools):
        super().__init__(tools, prepare_early=True)


class ClosureControl(V6):
    """Experimental only. Demonstrates why a spoken sign-off cannot seal a stream."""

    def start(self, request_id):
        super().start(request_id)
        self.attempted = False

    def observe(self, word):
        output = super().observe(word)
        if not self.attempted and self.parsed.words[-3:] == ["that", "is", "all"]:
            self.attempted = True
            product = super().finish()
            self.finished = False
            self.final_answer = None
            if product:
                output["commit"] = product
        return output


def closure_cases():
    cases = make_cases(partitions()[2], 2)
    for case in cases:
        end = case["words"].index("thank")
        case["words"][end:end] = ["that", "is", "all"]
    return cases


def regressions(cls, suite):
    # The historical evaluator supports acceptable product sets and abstention.
    previous = v3_stress.Agent
    try:
        v3_stress.Agent = cls
        return evaluate_cases(suite)
    finally:
        v3_stress.Agent = previous


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = ["submission_v6.py", "submission_v5.py", "submission_agent.py",
              "scripts/benchmark_v6.py", "scripts/v5_experiment.py",
              *[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/"agentx").glob("*.py"))]]
    scenarios = {
        "public_dev": read(ROOT / "official_kit/dev.jsonl"),
        "matched_signoff_prefixes": closure_cases(),
    }
    report = {"source_sha256": {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in source},
              "human_validation_requests": 0}
    for name, cases in scenarios.items():
        metrics = report[name] = {}
        variants = {"v5": V5, "v6": V6, "v6_prefetch": Prefetch}
        if name == "matched_signoff_prefixes":
            variants["unsafe_signoff_control"] = ClosureControl
        for key, cls in variants.items():
            stats, rows = measure(cls, "finish_only", cases)
            metrics[key] = stats
            if name == "public_dev" and key in {"v5", "v6"}:
                (OUT/f"{key}_public.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf8")
        print(name, {k:(r["accuracy"],r["wrong_commits"],r["early_words"],r["score"]) for k,r in metrics.items()}, flush=True)
    old_cases = [case for name in ("stress_open", "sealed_a", "sealed_b")
                 for case in read(ROOT/"validation"/(name+".jsonl"))]
    original = read(ROOT/"experiments/v3/stress_development.jsonl")
    for key, cls in (("v5", V5), ("v6", V6)):
        stats, predictions = regressions(cls, old_cases)
        report.setdefault("exposed_regression", {})[key] = stats
        report.setdefault("historical_stress", {})[key] = regressions(cls, original)[0]
        (OUT/f"{key}_regression.jsonl").write_text("".join(json.dumps(p)+"\n" for p in predictions),encoding="utf8")
    (OUT/"comparison.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    for name in ("exposed_regression", "historical_stress"):
        print(name, {k:(v["n"], v["accuracy"],v["wrong_commits"]) for k,v in report[name].items()}, flush=True)

if __name__ == "__main__":
    main()
