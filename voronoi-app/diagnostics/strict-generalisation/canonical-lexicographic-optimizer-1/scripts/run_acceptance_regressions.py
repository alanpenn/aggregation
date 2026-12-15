"""Hill 40 and Flat 40 acceptance regressions for the lexicographic optimiser.

Builds the real canonical problems (frozen exact covers + frozen inputs), loads the preserved
best optimised references, re-certifies F1-F5, and runs the revised optimiser. Does not modify
any frozen reference.
"""
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
REST = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"
OPT = Path(ROOT) / "diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/scripts"
sys.path.insert(0, str(REST))
sys.path.insert(0, str(OPT))

import canonical_core_restored as core
import certifier
import topological_eval as TE
from canonical_lexicographic_optimizer import LexicographicOptimizer

HILL_COVER = (Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/work/"
              "hill40-cover/a30e073331c3b3d636d325e22ee1fec0b15858c0b67b5e90fc27629e011a44b2/cover.json")
HILL_OPT = [206, 207, 376, 420, 435, 471, 543, 564, 591, 615, 633, 732, 777, 828, 873, 921,
            1028, 1039, 1049, 1072, 1075, 1195, 1263, 1288, 1342, 1362, 1382, 1400, 1417, 1439,
            1486, 1490]
FLAT_OPT = [293, 491, 510, 514, 595, 640, 714, 720, 781, 824, 844, 864, 979, 1012, 1064, 1137,
            1147, 1195, 1226, 1244, 1256, 1278, 1405, 1436, 1453, 1470, 1504, 1532]


def run_case(label, P, fps, start_sel, budget, expect_hill=False):
    cert0 = certifier.evaluate(P, sorted(start_sel), **fps)
    t0 = TE.evaluate(P, sorted(start_sel))
    opt = LexicographicOptimizer(P, fps, certifier, TE,
                                 budget_two_for_one=budget, budget_one_for_one=budget)
    out = opt.optimise(set(start_sel))
    cert1 = out["certificate"]
    res = {
        "label": label,
        "start": {"cardinality": len(set(start_sel)), "md_doorway": t0["md_doorway"],
                  "feasible": cert0["feasible"], "measured_rank": cert0["measured_winding_rank"],
                  "required_rank": cert0["required_winding_rank"]},
        "final": {"selection": out["selection"], "cardinality": out["final_cardinality"],
                  "md_doorway": out["final_md_doorway"],
                  "feasible": cert1["feasible"], "verdicts": cert1["verdicts"],
                  "measured_rank": cert1["measured_winding_rank"],
                  "required_rank": cert1["required_winding_rank"]},
        "history": out["history"],
        "stats": out["stats"],
        "algorithm_version": out["algorithm_version"],
    }
    return res


def hill_regression(budget=80000):
    P = core.canonical_hill40_problem(str(HILL_COVER))
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    # explicit deletability check for 1400,1417,1439,1486
    delcheck = {}
    for i in (1400, 1417, 1439, 1486):
        c = certifier.evaluate(P, sorted(set(HILL_OPT) - {i}), **fps)
        delcheck[str(i)] = c["feasible"]
    visible = P.visible_doors(range(len(P.lines)))
    res = run_case("hill-40", P, fps, HILL_OPT, budget, expect_hill=True)
    res["deletable_1400_1417_1439_1486"] = delcheck
    res["problem"] = {"regions": len(P.regions), "candidates": len(P.lines),
                      "doors": len(P.doors), "required_rank": P.required,
                      "served_any": len(visible), "fps": fps}
    return res


def flat_regression(budget=80000):
    P = core.canonical_flat40_problem()
    fps = {"settlement_fp": core.settlement_fingerprint(P),
           "candidate_fp": core.candidate_pool_fingerprint(P)}
    res = run_case("flat-40", P, fps, FLAT_OPT, budget)
    res["problem"] = {"regions": len(P.regions), "candidates": len(P.lines),
                      "doors": len(P.doors), "required_rank": P.required, "fps": fps}
    return res


if __name__ == "__main__":
    out_dir = Path(ROOT) / "diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/regressions"
    out_dir.mkdir(parents=True, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    budget = int(sys.argv[2]) if len(sys.argv) > 2 else 80000
    if which in ("hill", "all"):
        r = hill_regression(budget)
        (out_dir / "hill40-regression.json").write_text(json.dumps(r, indent=1))
        print("HILL", r["start"]["cardinality"], "->", r["final"]["cardinality"],
              "md", r["final"]["md_doorway"], "feasible", r["final"]["feasible"],
              "rank", r["final"]["measured_rank"], "deletable", r["deletable_1400_1417_1439_1486"])
    if which in ("flat", "all"):
        r = flat_regression(budget)
        (out_dir / "flat40-regression.json").write_text(json.dumps(r, indent=1))
        print("FLAT", r["start"]["cardinality"], "->", r["final"]["cardinality"],
              "md", r["final"]["md_doorway"], "feasible", r["final"]["feasible"],
              "rank", r["final"]["measured_rank"])
