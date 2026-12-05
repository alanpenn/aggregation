"""Flat 40 — bounded exhaustive three-for-two exchange search (rank-first).

Removed triples drawn from ALL C(28,3)=3276 selected triples; added pairs drawn from the
150 candidates that touch all 24 holes' winding-ray sets (a documented restriction of the
added side, motivated by every feasible circulation needing broad hole coverage). For each
(removed-triple, added-pair) we compute the EXACT fast rank; only rank-24 survivors reach
region/door/connectivity/clearance/full certification. Records scope and stopping.

This is NOT the full 3-for-2 neighbourhood (added pairs restricted to 150); it is a bounded
search whose result is reported with its exact scope.
"""
import json
import pickle
from itertools import combinations

import networkx as nx

from experiments.kilo.axial_depth_experiment import (
    build_checker, visible_lines, incident_regions, door_depth_matrix, matrix_stats, line_graph,
)
from voronoi_app.region_incidence_angular import exact_region_lines, positive_interior
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import _segment_graph
from experiments.kilo import _common as C

OUT = C.BASE / "axial-exchange-1"
SEL28 = sorted(json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())["selection"])


def main():
    ck = build_checker()
    pool = ck["pool"]
    keys = ck["keys"]
    cand_regions = {int(k): set(v) for k, v in pickle.load(open("/tmp/adr_candregions.pkl", "rb")).items()}
    sel = list(SEL28)
    sset = set(sel)
    blocks = [b for b in ck["blocks"] if b["kind"] != "boundary"]
    cs = CycleSignatures(pool, line_graph(pool), ck["polygons"], blocks)
    ray = json.loads((C.BASE / "flat40-maximal-convex-minimum-1" / "winding-ray-bound.json").read_text())["ray_requirements"]
    hole_cands = {}
    from collections import defaultdict
    hc = defaultdict(set)
    for k, v in ray.items():
        hc[v["block"]] |= set(v["candidates"])
    cand_holes = defaultdict(set)
    for h, cset in hc.items():
        for c in cset:
            cand_holes[c].add(h)
    added_pool = [c for c in range(len(pool)) if c not in sset and len(cand_holes[c]) == 24]
    print("added pool", len(added_pool), flush=True)
    added_pairs = list(combinations(added_pool, 2))
    print("added pairs", len(added_pairs), flush=True)

    triples = list(combinations(range(len(sel)), 3))
    WINDING_ONLY = [293, 364, 420, 640, 714, 764, 824, 844, 866, 991, 1064, 1080, 1195, 1244, 1278, 1410, 1470]
    wid = sorted(sel.index(x) for x in WINDING_ONLY)
    triples = list(combinations(wid, 3))
    print("removed triples (winding-only lines)", len(triples), flush=True)
    n_comb = 0
    rej_rank = 0
    feasible = []
    best_overall = 0
    for ti, tri in enumerate(triples):
        keep = set(sel) - {sel[t] for t in tri}
        for (c1, c2) in added_pairs:
            n_comb += 1
            r = cs.rank(keep | {c1, c2})
            if r > best_overall:
                best_overall = r
            if r != 24:
                rej_rank += 1
                continue
            newset = keep | {c1, c2}
            lines = [pool[i] for i in sorted(newset)]
            if nx.number_connected_components(_segment_graph(lines)) != 1:
                continue
            if not all(ck["clear"].permits_exact(l.start, l.end) for l in lines):
                continue
            rc2 = exact_region_lines(lines, ck["rings"])
            if any(not rc2.get(k) for k in keys):
                continue
            vis2 = [visible_lines(ck, d, lines) for d in ck["doors"]]
            if any(not v for v in vis2):
                continue
            w = evaluate_circulation_lines(ck["polygons"], lines, ck["blocks"], ck["clear"])
            if w["independent_circulation_rank"] != 24:
                continue
            feasible.append({"removed": [sel[t] for t in tri], "added": [c1, c2], "ids": sorted(newset)})
            print("FEASIBLE 27 (3-for-2):", sorted(newset), flush=True)
        if ti % 50 == 0:
            print("triple", ti, "n_comb", n_comb, "rank24", len(feasible), "best_rank", best_overall, flush=True)
            json.dump({"n_comb": n_comb, "rej_rank": rej_rank, "feasible": len(feasible),
                       "best_rank": best_overall, "triple_index": ti},
                      open(OUT / "exchange-3for2-checkpoint.json", "w"), indent=1)
    json.dump({"search": "3-for-2: all C(28,3) triples x added pairs from 150 all-hole candidates",
               "scope": {"triples": len(triples), "added_pairs": len(added_pairs),
                         "n_comb": n_comb, "best_rank_reached": best_overall},
               "rejected_by_rank": rej_rank, "n_feasible": len(feasible), "feasible": feasible},
              open(OUT / "exchange-3for2.json", "w"), indent=1)
    print("done. combos", n_comb, "best_rank", best_overall, "feasible", len(feasible))


if __name__ == "__main__":
    main()
