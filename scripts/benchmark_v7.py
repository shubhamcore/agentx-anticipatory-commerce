"""Compare V7 with V6 and audit speculative releases offline."""
import hashlib
import json
import re

from benchmark_v6 import ROOT, closure_cases, measure, read, regressions
from agentx.calibration import wilson_upper
import evaluate
from submission_v6 import Agent as V6
from submission_v7 import Agent as V7

OUT = ROOT / "outputs/v7"
POLICIES = ("unique_and_stable_2", "unique_and_stable_4", "unique_and_closed")
CLOSING = re.compile(r"\b(thank you|thanks|that is all|nothing else)$")
OPEN = {"not", "no", "wait", "actually", "sorry", "instead", "but", "or",
        "under", "above", "budget", "brand", "size", "uk", "only", "and"}


def proposal(agent):
    """Use only rows from the counted, complete category prefetch."""
    categories = agent.cons.accepted.get("category", ())
    if (
        not agent.parsed.words or len(categories) != 1 or agent.cons.n_hard() < 3
        or agent.parsed.pending_negation or not agent.parsed.last_token_complete
        or agent.parsed.words[-1] in OPEN or agent._completion_issues()
    ):
        return None
    key = (("category", next(iter(categories))),)
    if key not in agent.cache:
        return None
    rows = [row for row in agent.cache[key]
            if agent.matcher.matches(row, agent.cons)
            and agent.model_vocabulary.matches(row, agent.model_phrase)
            and not any(agent.model_vocabulary.matches(row, phrase)
                        for phrase in agent.excluded_models)]
    if len(rows) != 1:
        return None
    return rows[0]["id"]


def audit_releases(cases):
    """A single counted replay supplies prefixes for all three fixed rules."""
    rows = {policy: [] for policy in POLICIES}
    witnesses = {policy: 0 for policy in POLICIES}
    tools = evaluate.Tools()
    agent = V7(tools, prepare_early=True)
    challenger = V7(evaluate.Tools())
    for case in cases:
        tools.searches = 0
        agent.start(None)
        choices = {}
        previous = None
        stable = 0
        for position, word in enumerate(case["words"], 1):
            agent.observe(word)
            pid = proposal(agent)
            signature = (pid, agent.cons.key(), agent.model_phrase, frozenset(agent.excluded_models))
            stable = stable + 1 if signature == previous and pid else 0
            previous = signature
            if pid and len(choices) < len(POLICIES):
                if stable >= 2:
                    choices.setdefault(POLICIES[0], (position, pid))
                if stable >= 4:
                    choices.setdefault(POLICIES[1], (position, pid))
                if stable >= 2 and CLOSING.search(" ".join(agent.parsed.words)):
                    choices.setdefault(POLICIES[2], (position, pid))
        reported = agent.trace[-1]["filters"]
        final = agent.finish()
        for policy in POLICIES:
            choice = choices.get(policy)
            result = evaluate.score_one(case, [choice] if choice else [],
                                        final or (choice[1] if choice else None),
                                        tools.searches, reported)
            rows[policy].append(result)
            if choice and choice[0] < len(case["words"]):
                # Counterfactual, never used to fit or at runtime. Identical
                # observed prefix followed by a genuine request to abstain.
                challenger.start(None)
                challenger.words = case["words"][:choice[0]] + ["actually", "I", "am", "still", "undecided"]
                if challenger.finish() is not None or "unresolved_user_choice" not in challenger.final_reason:
                    raise AssertionError("Counterfactual no longer has the intended outcome")
                witnesses[policy] += 1
    stats = {}
    for policy, predictions in rows.items():
        s = evaluate.summarise(predictions)
        releases = sum(bool(row["commits"]) for row in predictions)
        s.update(releases=releases, verified_matched_prefix_counterexamples=witnesses[policy],
                 error_upper_95=wilson_upper(s["wrong_commits"], releases) if releases else None)
        stats[policy] = s
    return stats


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    source = ["submission_v7.py", "submission_v6.py", "submission_v5.py", "submission_agent.py",
              "scripts/benchmark_v7.py", "scripts/benchmark_v6.py", "scripts/v5_experiment.py",
              *[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/"agentx").glob("*.py"))]]
    report = {"source_sha256": {n: hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in source},
              "human_validation_requests": 0}
    public = read(ROOT / "official_kit/dev.jsonl")
    holdout = closure_cases()
    regress = [case for name in ("stress_open", "sealed_a", "sealed_b")
               for case in read(ROOT/"validation"/(name+".jsonl"))]
    for name, cases in (("public_dev", public), ("matched_prefix_stress", holdout)):
        report[name] = {}
        for version, cls in (("v6", V6), ("v7", V7)):
            summary, rows = measure(cls, "finish_only", cases)
            report[name][version] = summary
            if name == "public_dev" and version == "v7":
                (OUT/"v7_public.jsonl").write_text("".join(json.dumps(row)+"\n" for row in rows), encoding="utf8")
        print(name, {k:(v["accuracy"], v["wrong_commits"], v["score"]) for k,v in report[name].items()}, flush=True)
    report["early_release_experiments"] = {}
    for name, cases in (("public_dev", public), ("matched_prefix_stress", holdout)):
        stats = audit_releases(cases)
        report["early_release_experiments"][name] = stats
        print(name, {k:(v["releases"], v["wrong_commits"], v["early_words"], v["score"],
                       v["verified_matched_prefix_counterexamples"]) for k,v in stats.items()}, flush=True)
    report["exposed_regression"], predictions = regressions(V7, regress)
    report["historical_stress"], _ = regressions(V7, read(ROOT/"experiments/v3/stress_development.jsonl"))
    (OUT/"regression.jsonl").write_text("".join(json.dumps(row)+"\n" for row in predictions), encoding="utf8")
    (OUT/"comparison.json").write_text(json.dumps(report,indent=2)+"\n", encoding="utf8")
    print("exposed regression", report["exposed_regression"]["accuracy"], flush=True)
    print("historical stress", report["historical_stress"]["accuracy"], flush=True)


if __name__ == "__main__":
    main()
