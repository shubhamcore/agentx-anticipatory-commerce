"""Score the already-fitted error estimates on the validation families."""
import json
from v5_experiment import OUT, dump, fit, make_cases, partitions

model = json.loads((OUT / "selection.json").read_text())["cells"]
# Counts are sufficient statistics for Brier and reliability at each estimate.
observed = fit(make_cases(partitions()[1], 1))
covered = []
for key, cell in observed.items():
    if key in model:
        n, errors = cell["n"], cell["errors"]
        p = model[key]["p_error"]
        covered.append({"cell": key, "n": n, "errors": errors, "predicted_error": p,
                        "brier_sum": errors*(1-p)**2 + (n-errors)*p**2})
n = sum(c["n"] for c in covered)
dump("calibration.json", {"unit": "first eligible candidate per request",
                          "validation_opportunities":sum(c["n"] for c in observed.values()),
                          "covered": n, "cells":covered,
                          "brier":sum(c["brier_sum"] for c in covered)/n if n else None,
                          "weighted_absolute_cell_gap":sum(abs(c["errors"]-c["n"]*c["predicted_error"]) for c in covered)/n if n else None,
                          "limitations":"Correlated synthetic endings impose the error prevalence. Bounds treat requests as independent and are optimistic."})
