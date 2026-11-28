"""Fit, select and evaluate streaming policies. Run fit before final."""
import argparse
import csv
import hashlib
import json
import os
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
import random
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "official_kit")]
import evaluate
from agentx.calibration import wilson_upper
from submission_agent import Agent as V4
from submission_v5 import Agent as V5

OUT = ROOT / "outputs/v5"
SEED = 813901

def dump(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

@contextmanager
def mode(name):
    old = os.environ.get("AGENTX_POLICY")
    os.environ["AGENTX_POLICY"] = name
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("AGENTX_POLICY", None)
        else:
            os.environ["AGENTX_POLICY"] = old

def partitions():
    # Each brand/colour/category combination belongs to one cohort. Only
    # catalogue facts supply labels. The sampling unit is a product family.
    with (ROOT / "official_kit/catalogue.csv").open(encoding="utf-8-sig") as source:
        rows = list(csv.DictReader(source))
    families = defaultdict(list)
    for row in rows:
        if row["size"]:
            families[(row["brand"], row["colour"], row["category"])].append(row)
    groups = []
    for family, products in sorted(families.items()):
        sizes = defaultdict(list)
        for item in products:
            sizes[item["size"]].append(item)
        unique = [items[0] for items in sizes.values() if len(items) == 1]
        if len(unique) >= 2:
            groups.append((family, unique[:2]))
    random.Random(SEED).shuffle(groups)
    groups = groups[:96]
    n = len(groups)
    return groups[:n//2], groups[n//2:3*n//4], groups[3*n//4:]

def make_cases(groups, cohort):
    # Alternate surface forms by cohort. Shared prefix ends well before the
    # distinguishing suffix in each pair.
    tail = ["if you have it", "if you carry it", "if you stock it"][cohort]
    correction = ["actually size", "sorry I meant size", "wait make that size"][cohort]
    result = []
    for (brand, colour, category), (a, b) in groups:
        prefix = f"{brand} {colour} {category} size {a['size']} under 20000"
        for frame in (tail, "confirm these requirements"):
            start = prefix + " " + frame
            for suffix, target, tag in [("thank you very much", a, "control"),
                                        ("thank you very much " + correction + " " + b["size"], b, "delayed_correction"),
                                        ("thank you very much but must have teleportation", None, "late_constraint"),
                                        ("thank you very much still undecided", None, "ambiguity")]:
                words = (start + " " + suffix).split()
                result.append({"id": str(len(result)), "words": words, "target": target["product_id"] if target else None,
                               "tags": [tag, "confirmation" if frame.startswith("confirm") else "ordinary"]})
    return result

def first_opportunity(agent):
    gate = agent.trace[-1]["stopping"]
    if not gate["eligible"] or not agent.proposal:
        return None
    return gate["family"] + ("|revised" if agent.parsed.correction_events else "|plain")

def fit(cases):
    cells = defaultdict(lambda: {"n": 0, "errors": 0, "reward_share": 0.0})
    with mode("conservative"):
        agent = V4(evaluate.Tools())
        for case in cases:
            agent.start(None)
            for i, word in enumerate(case["words"], 1):
                agent.observe(word)
                key = first_opportunity(agent)
                if key is None:
                    continue
                cell = cells[key]
                cell["n"] += 1
                wrong = agent.proposal != case["target"]
                cell["errors"] += int(wrong)
                if not wrong:
                    cell["reward_share"] += 1 - i / len(case["words"])
                break
    for cell in cells.values():
        n, errors = cell["n"], cell["errors"]
        cell["p_error"] = (errors + .5) / (n + 1)
        cell["error_upper"] = wilson_upper(errors, n)
        cell["expected_gain"] = evaluate.W_EARLY * cell["reward_share"] / n - evaluate.P_WRONG * cell["p_error"]
    return dict(cells)

def candidate(model, strict):
    class Experimental(V4):
        def start(self, request_id):
            super().start(request_id)
            self.considered = False

        def observe(self, word):
            output = super().observe(word)
            output.pop("commit", None)
            if self.considered:
                return output
            key = first_opportunity(self)
            if key is None:
                return output
            self.considered = True
            cell = model.get(key)
            if cell and cell["expected_gain"] > 0:
                if not strict or (cell["n"] >= 30 and cell["errors"] == 0 and cell["error_upper"] <= .01):
                    output["commit"] = self.proposal
            return output
    return Experimental

def measure(cls, policy, cases):
    with mode(policy):
        results, lat = evaluate.run(cls, cases)
    summary = evaluate.summarise(results)
    summary["mean_ms_word"] = statistics.mean(lat) * 1000
    summary["p95_ms_word"] = sorted(lat)[int(.95 * (len(lat)-1))] * 1000
    summary["by_category"] = {}
    for tag in sorted({tag for row in results for tag in row["tags"]} | {"plain"}):
        subset = [row for row in results if tag in row["tags"] or (tag == "plain" and not row["tags"])]
        if subset:
            summary["by_category"][tag] = evaluate.summarise(subset)
    return summary, results

def fingerprint():
    files = [ROOT/"submission_v5.py", ROOT/"submission_agent.py", Path(__file__).resolve(),
             ROOT/"models/commit_risk.json", *sorted((ROOT/"agentx").glob("*.py"))]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

def run(stage):
    OUT.mkdir(parents=True, exist_ok=True)
    train, validation, final = partitions()
    if stage == "fit":
        model = fit(make_cases(train, 0))
        suite = make_cases(validation, 1)
        variants = {"v4": (V4, "confirmed"), "closing_rule": (V4, "heuristic"),
                    "statistical": (candidate(model, False), "conservative"),
                    "hybrid": (candidate(model, True), "conservative"),
                    "safe_completion": (V5, "finish_only")}
        results = {k: measure(cls, policy, suite)[0] for k,(cls,policy) in variants.items()}
        eligible = [k for k,s in results.items() if s["wrong_commits"] == 0 and s["accuracy"] >= results["v4"]["accuracy"]]
        # Require demonstrated positive validation earliness to replace the
        # completion strategy. Equal-score ties favour fewer speculative reads.
        winner = max(eligible, key=lambda k: (results[k]["score"], -results[k]["searches"], k=="safe_completion"))
        dump("selection.json", {"seed": SEED, "families": list(map(len,(train,validation,final))),
                                "training_requests": len(train)*8, "cells": model, "validation": results,
                                "selected": winner, "source": fingerprint()})
        print("Validation", {k:(s["accuracy"],s["wrong_commits"],s["score"]) for k,s in results.items()}, winner)
        return
    selection = json.loads((OUT/"selection.json").read_text())
    if selection["source"] != fingerprint() or selection["selected"] != "safe_completion":
        raise SystemExit("Selection or frozen source does not match release")
    public = read(ROOT/"official_kit/dev.jsonl")
    report = {}
    for name, cases in [("public_dev", public), ("synthetic_final", make_cases(final, 2))]:
        report[name] = {}
        for label, cls, policy in [("v4",V4,"confirmed"),("v5",V5,"finish_only")]:
            summary, rows = measure(cls,policy,cases)
            report[name][label] = summary
            if name=="public_dev" and label=="v5":
                (OUT/"official_v5.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    regression = []
    for name in ("stress_open","sealed_a","sealed_b"):
        for row in read(ROOT / "validation" / (name+".jsonl")):
            regression.append(row)
    # Prior authored tests accept a set of products. Preserve those semantics.
    from v3_stress import evaluate_cases
    import v3_stress
    try:
        v3_stress.Agent = V5
        report["exposed_regression"] = evaluate_cases(regression)[0]
        report["original_stress"] = evaluate_cases(read(ROOT/"experiments/v3/stress_development.jsonl"))[0]
        for name in ("confirmation_respected","post_confirmation_change"):
            report[name] = evaluate_cases(read(ROOT/"outputs/v4"/(name+"_cases.jsonl")))[0]
    finally:
        v3_stress.Agent = V4
    dump("comparison.json", report)
    for name in ("public_dev","synthetic_final"):
        for label, s in report[name].items():
            print(name,label,{k:s[k] for k in ("requests","accuracy","wrong_commits","early_words","score","wasted","mean_ms_word","p95_ms_word")})

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("stage",choices=("fit","final"))
    run(ap.parse_args().stage)
