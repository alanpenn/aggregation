"""Stage B — cut-generation for the loop-closure constraint.

Exact necessary constraints already encoded:
  * convex-region coverage (596 regions, incidence-B.json)
  * 384 forward winding rays
The winding validator additionally requires, for every hole, a closed bounded axial
face enclosing it. We generate this as an iterated ILP:

  solve min sum x  s.t. region cover + ray cover + no-good cuts
  validate the chosen set with the EXACT production winding validator
  if it fails any hole, add a no-good cut excluding exactly that subset
  repeat until the validator passes.

A no-good cut is a SOUND necessary constraint ONLY if every set it excludes is
genuinely infeasible; we add it only after the exact validator certifies the set
fails (so the excluded set is provably infeasible). The resulting minimum is a
valid upper-bound construction (a feasible loop-valid map), NOT a lower bound,
unless an additional certificate is produced. We report it as such.
"""
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix, vstack, csr_matrix

from experiments.kilo import _common as C
from voronoi_app.angular import LineClearance
from voronoi_app.batch_methods import _settlement
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

OUT = C.BASE / "convex-nerve-1" / "stageB"


def main(max_iter=200, time_limit=150):
    inputs = C.load_inputs()
    opened, occ, acc, B = C.domain(inputs)
    clear = LineClearance(acc, B, original_obstacles=occ.values())
    lines = C.load_lines().candidates
    blocks = inputs["topology"]["topology"]["occupied_blocks"]
    settlement = _settlement(inputs)[0]

    inc = json.load(open(C.Path("diagnostics/strict-generalisation/flat40-maximal-convex-axial-selection-1/incidence-B.json")))
    by_region = inc["by_region"]
    ray = json.load(open(C.Path("diagnostics/strict-generalisation/flat40-maximal-convex-minimum-1/winding-ray-bound.json")))["ray_requirements"]
    N = len(lines)

    base_reqs = [set(v) for v in by_region.values()] + [set(v["candidates"]) for v in ray.values()]
    M = len(base_reqs)
    A_base = lil_matrix((M, N), dtype=float)
    for r, cs in enumerate(base_reqs):
        for c in cs:
            A_base[r, c] = 1
    A_base = A_base.tocsr()
    lb_base = np.ones(M)

    nogoods = []  # list of sets (candidate indices) proven infeasible by validator
    history = []
    t0 = time.time()
    best = None
    for it in range(max_iter):
        if nogoods:
            rows = []
            data = []
            cols = []
            for gi, g in enumerate(nogoods):
                for c in g:
                    rows.append(gi); cols.append(c); data.append(1.0)
            # sum_{i in g} x_i <= |g|-1  ->  sum x_i <= |g|-1
            Gn = lil_matrix((len(nogoods), N))
            for r, c, v in zip(rows, cols, data):
                Gn[r, c] = v
            A = vstack([A_base, Gn.tocsr()]).tocsr()
            lb = np.concatenate([lb_base, np.full(len(nogoods), -np.inf)])
            ub = np.concatenate([np.full(M, np.inf), np.array([len(g) - 1 for g in nogoods], dtype=float)])
        else:
            A = A_base; lb = lb_base; ub = np.full(M, np.inf)
        res = milp(np.ones(N), constraints=LinearConstraint(A, lb, ub),
                   integrality=np.ones(N), bounds=Bounds(0, 1),
                   options={"time_limit": time_limit, "mip_rel_gap": 0})
        if res.status != 0:
            print("ILP non-optimal status", res.status, res.message)
            break
        sel = [i for i in range(N) if res.x[i] > 0.5]
        chosen = [lines[i] for i in sel]
        r = evaluate_circulation_lines(settlement, chosen, blocks, clear)
        ok = r["circulation_constraints_satisfied"]
        history.append({"iter": it, "objective": res.fun, "n": len(sel),
                        "winding_rank": r["independent_circulation_rank"],
                        "missing": len(r["missing_axial_rings"]), "valid": ok})
        print(f"iter {it} n={len(sel)} rank={r['independent_circulation_rank']}/24 missing={len(r['missing_axial_rings'])} valid={ok}  t={time.time()-t0:.0f}s", flush=True)
        if ok:
            best = sel
            print("FEASIBLE loop-valid map at", len(sel), "lines:", sel)
            break
        nogoods.append(set(sel))
    result = {"history": history, "best": best, "n_nogoods": len(nogoods)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cut-generation.json").write_text(json.dumps(result, indent=1))
    print("written", OUT / "cut-generation.json")


if __name__ == "__main__":
    main()
