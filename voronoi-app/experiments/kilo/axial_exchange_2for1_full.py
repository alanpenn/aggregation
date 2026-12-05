"""Flat 40 — complete two-for-one exchange search using the exact fast rank screen.

The winding rank is screened with dynamic_winding.CycleSignatures.rank, which is an EXACT
GF(2) rank (verified equal to the full face validator) and ~3000x faster. A candidate is
only accepted to full certification after passing region coverage, authoritative doorway
visibility, the exact rank screen (=24), connectivity and clearance.

This searches the COMPLETE two-for-one neighbourhood over all 378 selected pairs and all
1534-28 unselected candidates (needed to be exhaustive given fast screening).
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
    blocks = [b for b in ck["blocks"] if b["kind"] != "boundary"]
    print("building exact fast rank signatures...", flush=True)
    cs = CycleSignatures(pool, line_graph(pool), ck["polygons"], blocks)
    print("rank(28) =", cs.rank(set(sel)), flush=True)

    M28 = door_depth_matrix(line_graph(sel_lines), vis, n_doors)
    base_mean = matrix_stats(M28, n_doors)["mean"]

    door_cache = {}

    def cand_doors(c):
        if c in door_cache:
            return door_cache[c]
        line = pool[c]
        s = {o for o, inc in enumerate(inc_regions)
             if any(positive_interior(line.start, line.end, ck["planes"][k]) for k in inc)}
        door_cache[c] = s
        return s

    cands = [c for c in range(len(pool)) if c not in sset]
    n_comb = 0
    rej_reg = rej_door = rej_rank = rej_full = 0
    feasible = []
    for (a, b) in combinations(range(len(sel)), 2):
        removed = {a, b}
        keep = set(sel) - {sel[a], sel[b]}
        need_reg = {k for k in keys if region_by[k] and region_by[k] <= removed}
        need_door = {o for o, v in enumerate(vis) if v and v <= removed}
        base_rank_ok = None
        for c in cands:
            n_comb += 1
            if not need_reg <= cand_regions.get(c, set()):
                rej_reg += 1; continue
            if need_door and not need_door <= cand_doors(c):
                rej_door += 1; continue
            newset = keep | {c}
            if cs.rank(newset) != 24:
                rej_rank += 1; continue
            lines = [pool[i] for i in sorted(newset)]
            if nx.number_connected_components(_segment_graph(lines)) != 1:
                rej_full += 1; continue
            if not all(ck["clear"].permits_exact(l.start, l.end) for l in lines):
                rej_full += 1; continue
            rc2 = exact_region_lines(lines, ck["rings"])
            if any(not rc2.get(k) for k in keys):
                rej_full += 1; continue
            vis2 = [visible_lines(ck, d, lines) for d in ck["doors"]]
            if any(not v for v in vis2):
                rej_full += 1; continue
            w = evaluate_circulation_lines(ck["polygons"], lines, ck["blocks"], ck["clear"])
            if w["independent_circulation_rank"] != 24 or w["lines_crossing_effective_occupied_space"]:
                rej_full += 1; continue
            M2 = door_depth_matrix(line_graph(lines), vis2, n_doors)
            st = matrix_stats(M2, n_doors)
            feasible.append({"removed": [sel[a], sel[b]], "added": c, "ids": sorted(newset),
                             "doorway_mean": st["mean"], "doorway_delta": st["mean"] - base_mean,
                             "stats": st})
            print("FEASIBLE 27:", sorted(newset), "removed", (sel[a], sel[b]), "added", c,
                  "doorMean %.4f d%.4f" % (st["mean"], st["mean"] - base_mean), flush=True)
        json.dump({"n_combinations": n_comb, "rej_region": rej_reg, "rej_door": rej_door,
                   "rej_rank": rej_rank, "rej_full": rej_full, "n_feasible": len(feasible),
                   "pairs_done": (a, b)},
                  open(OUT / "exchange-2for1-full-checkpoint.json", "w"), indent=1)
    result = {
        "search": "COMPLETE two-for-one over all 378 pairs x all 1506 unselected candidates",
        "exhaustive": True,
        "n_combinations_tested": n_comb,
        "rejected_by_region_screen": rej_reg, "rejected_by_door_screen": rej_door,
        "rejected_by_rank_screen": rej_rank, "rejected_by_full_certification": rej_full,
        "n_feasible": len(feasible), "base_28_doorway_mean": base_mean, "feasible": feasible,
    }
    (OUT / "exchange-2for1-full.json").write_text(json.dumps(result, indent=1))
    print("done. combos", n_comb, "feasible", len(feasible))


if __name__ == "__main__":
    main()
