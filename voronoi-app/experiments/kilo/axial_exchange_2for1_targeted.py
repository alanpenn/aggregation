"""Flat 40 — Stage 1 targeted two-for-one exchange search.

Restriction (documented): removed pairs drawn from the 17 lines whose single deletion fails
ONLY winding (the collective-replaceability candidates), and the added line drawn from the
160 candidates whose winding-ray candidate set touches all 24 holes' ray sets. This is a
TARGETED SUBSET of the full 2-for-1 neighbourhood, chosen because the winding rank gate is
the binding constraint; it is not claimed exhaustive.

For each pair, exact necessary screens (region coverage of regions covered only by the pair;
doorway visibility of doors visible only through the pair), then full certification
(connectivity, circulation rank 24, clearance). Records every feasible 27-line map plus
search scope / rejection counts, and fixed-doorway depth for each feasible map.
"""
import json
import pickle
from collections import Counter, defaultdict
from itertools import combinations

import networkx as nx

from experiments.kilo.axial_depth_experiment import (
    build_checker, visible_lines, incident_regions, door_depth_matrix, matrix_stats, line_graph,
)
from voronoi_app.region_incidence_angular import exact_region_lines, positive_interior
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import _segment_graph
from experiments.kilo import _common as C

OUT = C.BASE / "axial-exchange-1"
SEL28 = sorted(json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())["selection"])
WINDING_ONLY = [293, 364, 420, 640, 714, 764, 824, 844, 866, 991, 1064, 1080, 1195, 1244, 1278, 1410, 1470]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ck = build_checker()
    pool = ck["pool"]
    keys = ck["keys"]
    n_doors = len(ck["doors"])
    cand_regions = {int(k): set(v) for k, v in pickle.load(open("/tmp/adr_candregions.pkl", "rb")).items()}
    sel = list(SEL28)
    sset = set(sel)
    sel_lines = [pool[i] for i in sel]
    rc = exact_region_lines(sel_lines, ck["rings"])
    region_by = {k: set(rc[k]) for k in keys}
    vis = [set(visible_lines(ck, d, sel_lines)) for d in ck["doors"]]
    inc_regions = [set(incident_regions(ck, ck["doors"][o])) for o in range(n_doors)]

    ray = json.loads((C.BASE / "flat40-maximal-convex-minimum-1" / "winding-ray-bound.json").read_text())["ray_requirements"]
    hole_cands = defaultdict(set)
    for k, v in ray.items():
        hole_cands[v["block"]] |= set(v["candidates"])
    cand_holes = defaultdict(set)
    for h, cs in hole_cands.items():
        for c in cs:
            cand_holes[c].add(h)
    added_pool = [c for c in range(len(pool)) if c not in sset and len(cand_holes[c]) == 24]
    print("added candidate pool (touch all 24 holes):", len(added_pool), flush=True)

    door_cache = {}

    def cand_doors(c):
        if c in door_cache:
            return door_cache[c]
        line = pool[c]
        s = set()
        for o, inc in enumerate(inc_regions):
            if any(positive_interior(line.start, line.end, ck["planes"][k]) for k in inc):
                s.add(o)
        door_cache[c] = s
        return s

    # base 28 depth
    M28 = door_depth_matrix(line_graph(sel_lines), vis, n_doors)
    base_mean = matrix_stats(M28, n_doors)["mean"]

    wr_idx = [sel.index(x) for x in WINDING_ONLY]
    n_comb = 0
    rej_reg = rej_door = rej_full = 0
    feasible = []
    for (a, b) in combinations(wr_idx, 2):
        removed = {a, b}
        need_reg = {k for k in keys if region_by[k] and region_by[k] <= removed}
        need_door = {o for o, v in enumerate(vis) if v and v <= removed}
        for c in added_pool:
            n_comb += 1
            if not need_reg <= cand_regions.get(c, set()):
                rej_reg += 1; continue
            if need_door and not need_door <= cand_doors(c):
                rej_door += 1; continue
            new_sel = [sel[x] for x in range(len(sel)) if x not in removed] + [c]
            lines = [pool[i] for i in new_sel]
            w = evaluate_circulation_lines(ck["polygons"], lines, ck["blocks"], ck["clear"])
            if w["independent_circulation_rank"] != 24 or w["lines_crossing_effective_occupied_space"]:
                rej_full += 1; continue
            if nx.number_connected_components(_segment_graph(lines)) != 1:
                rej_full += 1; continue
            if not all(ck["clear"].permits_exact(l.start, l.end) for l in lines):
                rej_full += 1; continue
            # authoritative coverage + doors
            rc2 = exact_region_lines(lines, ck["rings"])
            if any(not rc2.get(k) for k in keys):
                rej_full += 1; continue
            vis2 = [visible_lines(ck, d, lines) for d in ck["doors"]]
            if any(not v for v in vis2):
                rej_full += 1; continue
            M2 = door_depth_matrix(line_graph(lines), vis2, n_doors)
            st = matrix_stats(M2, n_doors)
            feasible.append({"removed": [sel[a], sel[b]], "added": c, "ids": sorted(new_sel),
                             "doorway_mean": st["mean"], "doorway_delta": st["mean"] - base_mean,
                             "stats": st})
            print("FEASIBLE 27:", sorted(new_sel), "removed", (sel[a], sel[b]), "added", c,
                  "doorMean %.4f d%.4f" % (st["mean"], st["mean"] - base_mean), flush=True)
    result = {
        "search": "targeted two-for-one: remove 2 winding-only lines, add 1 of 160 all-hole candidates",
        "restricted_not_exhaustive": True,
        "removed_pool_size": len(wr_idx), "added_pool_size": len(added_pool),
        "n_combinations_tested": n_comb,
        "rejected_by_region_screen": rej_reg, "rejected_by_door_screen": rej_door,
        "rejected_by_full_certification": rej_full, "n_feasible": len(feasible),
        "base_28_doorway_mean": base_mean, "feasible": feasible,
    }
    (OUT / "exchange-2for1-targeted.json").write_text(json.dumps(result, indent=1))
    print("done. combos", n_comb, "feasible", len(feasible))


if __name__ == "__main__":
    main()
