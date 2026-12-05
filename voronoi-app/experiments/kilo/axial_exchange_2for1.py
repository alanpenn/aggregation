"""Flat 40 — bounded two-for-one exchange search from the certified 28-line map.

Read-only. For every pair {a,b} of the 28 selected lines and every unselected candidate c,
form the 27-line set (28 - {a,b} + {c}) and test the mandatory constraints with a fast
screen followed by full exact certification:

  screen 1 (region coverage): every region covered only by {a,b} among the 28 must be
     covered by c. (necessary; cheap)
  screen 2 (doorway): every doorway whose 28-visible lines are all within {a,b} must be
     visible from c (authoritative 596 physical predicate).
  full: connectivity (noded segment graph), circulation rank 24, clearance.

Records every fully feasible 27-line map and summarises the search scope and rejection
counts. Never modifies the certified 28-line map.

Also computes fixed-doorway depth for each feasible map vs the 28-map.
"""
import json
import pickle
from collections import defaultdict, Counter
from itertools import combinations

import networkx as nx
import numpy as np

from experiments.kilo.axial_depth_experiment import (
    build_checker, visible_lines, door_depth_matrix, matrix_stats, line_graph,
)
from voronoi_app.region_incidence_angular import exact_region_lines
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import _segment_graph
from experiments.kilo import _common as C

OUT = C.BASE / "axial-exchange-1"
SEL28 = sorted(json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())["selection"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ck = build_checker()
    pool = ck["pool"]
    n_doors = len(ck["doors"])
    keys = ck["keys"]
    cand_regions = {int(k): set(v) for k, v in pickle.load(open("/tmp/adr_candregions.pkl", "rb")).items()}

    sel = list(SEL28)
    sel_lines = [pool[i] for i in sel]
    # region coverage of the 28 (local -> set regions)
    rc = exact_region_lines(sel_lines, ck["rings"])
    # invert: region -> set of local indices
    region_by = {k: set(rc[k]) for k in keys}
    # door visibility of 28 (local indices)
    vis = [visible_lines(ck, d, sel_lines) for d in ck["doors"]]
    # base 28 depth matrix
    g28 = line_graph(sel_lines)
    M28 = door_depth_matrix(g28, vis, n_doors)

    # reconstruct each candidate's coverage mask in terms of region keys (already cand_regions)
    # and its door visibility (compute lazily per candidate)
    door_regions = [set() for _ in range(n_doors)]
    # incident regions per door are fixed; compute candidate -> doors it can serve
    from experiments.kilo.axial_depth_experiment import incident_regions
    from voronoi_app.region_incidence_angular import positive_interior
    inc_regions = [set(incident_regions(ck, ck["doors"][o])) for o in range(n_doors)]

    def cand_doors(cid):
        line = pool[cid]
        serve = set()
        for o in range(n_doors):
            for k in inc_regions[o] and inc_regions[o]:
                if k in inc_regions[o] and positive_interior(line.start, line.end, ck["planes"][k]):
                    serve.add(o); break
        return serve

    # Which regions does each selected line uniquely cover (only via it) - precompute union per removal
    selected_set = set(sel)

    def screen_regions(removed):
        # regions covered by the 28 where all covering lines are in `removed`
        need = set()
        for k in keys:
            covs = region_by[k]
            if covs and covs <= removed:
                need.add(k)
        return need

    def screen_doors(removed):
        # doors whose 28-visible lines are all in `removed`
        need = set()
        for o, v in enumerate(vis):
            if v and set(v) <= removed:
                need.add(o)
        return need

    # search scope
    n_pairs = 0
    rej_region = rej_door = rej_full = 0
    feasible = []
    # cache per unique (removed-pair) the required regions/doors
    candidates_all = [c for c in range(len(pool)) if c not in selected_set]
    # screen with necessary conditions, then full-validate survivors
    tested = 0
    for (li, lj) in combinations(range(len(sel)), 2):
        removed = {li, lj}
        need_regions = screen_regions(removed)
        need_doors = screen_doors(removed)
        # quick necessary: some candidate must cover need_regions and serve need_doors
        # prefilter candidates by region coverage superset of need_regions
        for c in candidates_all:
            n_pairs += 1
            if not need_regions <= cand_regions.get(c, set()):
                rej_region += 1
                continue
            if need_doors:
                cd = cand_doors(c)
                if not need_doors <= cd:
                    rej_door += 1
                    continue
            # form the 27-line set
            new_sel = [sel[x] for x in range(len(sel)) if x not in removed] + [c]
            lines = [pool[i] for i in new_sel]
            # full certification
            w = evaluate_circulation_lines(ck["polygons"], lines, ck["blocks"], ck["clear"])
            if w["independent_circulation_rank"] != 24 or w["lines_crossing_effective_occupied_space"]:
                rej_full += 1
                continue
            g = _segment_graph(lines)
            if nx.number_connected_components(g) != 1:
                rej_full += 1
                continue
            if not all(ck["clear"].permits_exact(l.start, l.end) for l in lines):
                rej_full += 1
                continue
            # recheck coverage+doors authoritatively (should pass by construction)
            rc2 = exact_region_lines(lines, ck["rings"])
            if any(not rc2.get(k) for k in keys):
                rej_full += 1
                continue
            vis2 = [visible_lines(ck, d, lines) for d in ck["doors"]]
            if any(not v for v in vis2):
                rej_full += 1
                continue
            tested += 1
            gl = line_graph(lines)
            M2 = door_depth_matrix(gl, vis2, n_doors)
            st = matrix_stats(M2, n_doors)
            feasible.append({"removed": [sel[li], sel[lj]], "added": c,
                             "ids": sorted(new_sel), "doorway_mean": st["mean"],
                             "doorway_stats": st})
            print("FEASIBLE 27:", sorted(new_sel), "removed", (sel[li], sel[lj]), "added", c,
                  "doorMean", round(st["mean"], 4), flush=True)
        # checkpoint every pair
        if (li + lj) % 7 == 0:
            json.dump({"n_combinations": n_pairs, "rej_region": rej_region, "rej_door": rej_door,
                       "rej_full": rej_full, "n_feasible": len(feasible)},
                      open(OUT / "exchange-2for1-checkpoint.json", "w"), indent=1)

    result = {"search": "two-for-one (remove 2 selected from 28, add 1 unselected)",
              "n_selected": len(sel), "pool": len(pool),
              "n_combinations_tested": n_pairs,
              "rejected_by_region_screen": rej_region,
              "rejected_by_door_screen": rej_door,
              "rejected_by_full_certification": rej_full,
              "n_feasible": len(feasible), "feasible": feasible}
    (OUT / "exchange-2for1.json").write_text(json.dumps(result, indent=1))
    print("done. combinations", n_pairs, "feasible", len(feasible))


if __name__ == "__main__":
    main()
