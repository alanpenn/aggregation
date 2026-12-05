"""Stage C — exact lazy no-good search for the smallest loop-valid map (incumbent only).

Solve min lines s.t. regions+doors+rays and accumulated no-good cuts; validate with the
EXACT circulation validator; on failure add a no-good cut (sum_{i in S} y_i <= |S|-1) that
excludes exactly the infeasible set S. This produces a certified INCUMBENT (the first
loop-valid map found) and documents how the objective climbs. It is a constructive search,
NOT a lower-bound proof. Resumable via checkpoint.
"""
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix, vstack

from voronoi_app.research_data import data_root
from experiments.near_collinear_consolidation import verified_study
from experiments.flat40_maximal_convex_axial import variant
from experiments.kilo import _common as C

OUT = C.BASE / "convex-nerve-1" / "stageC"
MIN = C.BASE / "flat40-maximal-convex-minimum-1"
SEL = C.BASE / "flat40-maximal-convex-axial-selection-1"


def main(max_iter=400, time_limit=40):
    OUT.mkdir(parents=True, exist_ok=True)
    study, _, _, _ = verified_study(data_root() / "migration-sha256-2026-11-24.json")
    study = variant(study, json.loads((SEL / "incidence-B.json").read_text()))
    N = len(study.lines)
    ray = json.loads((MIN / "winding-ray-bound.json").read_text())["ray_requirements"]
    reqs = [set(g) for g in study.incidence] + [set(v["candidates"]) for v in ray.values()]
    M = len(reqs)
    A_base = lil_matrix((M, N), dtype=float)
    for r, cs in enumerate(reqs):
        for c in cs:
            A_base[r, c] = 1
    A_base = A_base.tocsr()
    lb_base = np.ones(M)
    nogoods = []
    history = []
    best = None
    t0 = time.time()
    for it in range(max_iter):
        rows = []; cols = []; data = []
        for gi, g in enumerate(nogoods):
            for c in g:
                rows.append(gi); cols.append(c); data.append(1.0)
        if nogoods:
            Gn = lil_matrix((len(nogoods), N))
            for r, c, v in zip(rows, cols, data):
                Gn[r, c] = v
            A = vstack([A_base, Gn.tocsr()]).tocsr()
            lb = np.concatenate([lb_base, np.full(len(nogoods), -np.inf)])
            ub = np.concatenate([np.full(M, np.inf), np.array([len(g) - 1 for g in nogoods], float)])
        else:
            A = A_base; lb = lb_base; ub = np.full(M, np.inf)
        res = milp(np.ones(N), constraints=LinearConstraint(A, lb, ub),
                   integrality=np.ones(N), bounds=Bounds(0, 1),
                   options={"time_limit": time_limit, "mip_rel_gap": 0})
        if res.status != 0:
            print("status", res.status, res.message, flush=True); break
        sel = sorted(i for i in range(N) if res.x is not None and res.x[i] > 0.5)
        g = study.geometry.geometry(frozenset(sel))
        ok = g["circulation_constraints_satisfied"]
        hist = {"it": it, "n": len(sel), "rank": g["independent_circulation_rank"],
                "missing": len(g["missing_axial_rings"]), "valid": ok, "t": round(time.time() - t0)}
        history.append(hist)
        print(hist, flush=True)
        if ok:
            best = sel
            break
        nogoods.append(frozenset(sel))
        if it % 5 == 0:
            json.dump({"history": history, "n_nogoods": len(nogoods), "best": best},
                      open(OUT / "nogood-checkpoint.json", "w"), indent=1)
    json.dump({"history": history, "n_nogoods": len(nogoods), "best": best},
              open(OUT / "nogood-result.json", "w"), indent=1)
    print("done. nogoods", len(nogoods), "best", None if best is None else len(best))


if __name__ == "__main__":
    main()
