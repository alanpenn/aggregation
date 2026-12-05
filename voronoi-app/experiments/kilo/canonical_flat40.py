"""Canonical Flat 40 benchmark (Profile C): deterministic greedy init -> certify -> deletion/exchange.

Run once; caches greedy selection in the output dir. Does NOT seed with the certified 28-line map.
"""
import json
import os
import pickle
import time

from experiments.kilo.canonical_core import (
    canonical_problem_corrected_flat40, obstacle_tuples, certify,
)
from voronoi_app.exact_axial import greedy_selection, _segment_graph
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.batch_methods import _settlement
import networkx as nx

OUT = "diagnostics/strict-generalisation/axial-canonical-algorithm-1"


def full_reject(problem, selected):
    """Return reason if infeasible, else None. Used as deletion test oracle."""
    pool = problem["pool"]
    sel = sorted(selected)
    lines = [pool.candidates[i] for i in sel]
    covered = set().union(*(pool.covers[i] for i in sel)) if sel else set()
    if covered != set(problem["regions"]):
        return "F1"
    if nx.number_connected_components(_segment_graph(lines)) != 1:
        return "F3"
    if not all(problem["clearance"].permits_exact(l.start, l.end) for l in lines):
        return "F5"
    polygons, _, _ = _settlement(problem["inputs"])
    blocks = problem["inputs"]["topology"]["topology"]["occupied_blocks"]
    w = evaluate_circulation_lines(polygons, lines, blocks, problem["clearance"])
    required = len([b for b in blocks if b["kind"] != "boundary"])
    if w["independent_circulation_rank"] != required:
        return "F4"
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    p = canonical_problem_corrected_flat40()
    obs = obstacle_tuples(p)
    cache = OUT + "/greedy-selection.pkl"
    t0 = time.time()
    if os.path.exists(cache):
        sel = set(pickle.load(open(cache, "rb")))
        print("loaded cached greedy", len(sel))
    else:
        sel, groups, graph = greedy_selection(p["pool"], p["regions"], p["accessible"], obs)
        pickle.dump(sorted(sel), open(cache, "wb"))
        print("greedy computed", len(sel), "in %.0fs" % (time.time() - t0))
    ok, why = certify(p, sel)
    print("greedy certified:", ok, why, "| cardinality", len(sel))
    # redundancy deletion under FULL validation
    changed = True
    while changed:
        changed = False
        for index in sorted(sel):
            trial = sel - {index}
            if full_reject(p, trial) is None:
                sel = trial
                changed = True
                break
    ok, why = certify(p, sel)
    print("after deletion:", len(sel), ok, why)
    result = {"profile": "C", "greedy_initial": len(pickle.load(open(cache, "rb"))),
              "after_deletion": len(sel), "certified": ok, "reason": why,
              "selection": sorted(sel), "seconds_greedy": round(time.time() - t0, 1)}
    json.dump(result, open(OUT + "/flat40-benchmark.json", "w"), indent=1)
    print("written flat40-benchmark.json")


if __name__ == "__main__":
    main()
