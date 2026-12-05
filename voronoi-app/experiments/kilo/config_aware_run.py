"""Run V1 (rank-aware) and V2 (config-aware) selectors on corrected Flat 40, with shared reduction."""
import json
import os
import time

from experiments.kilo.config_aware_core import AuthProblem
from experiments.kilo.config_aware_select import Sel
from experiments.kilo.invariance_common import mean_depths

OUT = "diagnostics/strict-generalisation/axial-configuration-aware-selection-1"


def run(P, variant):
    s = Sel(P)
    t0 = time.time()
    raw = s.construct(variant)
    cons_n = len(raw); cons_rank = P.rank(raw)
    rep, r = s.repair_rank(raw)
    conn = s.connect(rep)
    # certify before reduction (may still need doorway/coverage checks)
    pre = s.feasible(conn)
    red = s.dele(conn)
    ex, tested = s.two_for_one(red)
    red2 = s.dele(ex)
    final = s.feasible(red2)
    res = {"variant": variant, "constructed": cons_n, "constructed_rank": cons_rank,
           "repaired": len(rep), "connected": len(conn), "pre_reduction_feasible": pre is None,
           "pre_reduction_failure": pre, "after_deletion": len(red),
           "after_two_for_one": len(ex), "final": len(red2), "final_feasible": final is None,
           "final_failure": final, "two_for_one_tested": tested, "seconds": round(time.time() - t0, 1),
           "selection": sorted(red2)}
    return res


if __name__ == "__main__":
    import sys
    P = AuthProblem()
    store = {}
    path = OUT + "/selector-variants.json"
    if os.path.exists(path):
        store = json.load(open(path))
    variants = sys.argv[1:] or ["V1", "V2"]
    for v in variants:
        r = run(P, v)
        store[v] = r
        json.dump(store, open(path, "w"), indent=1)
        print(v, "constructed", r["constructed"], "-> final", r["final"], "feasible", r["final_feasible"], flush=True)
    print("done")
