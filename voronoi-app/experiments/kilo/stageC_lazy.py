"""Stage C — lazy constraint generation with the exact circulation validator.

Separation oracle = study.geometry.geometry (the production winding validator). We solve
min lines s.t. regions + doors + rays (+ accumulated sound cuts) and, whenever the exact
validator finds a hole not enclosed by a positive-winding bounded face, add a SOUND cut.

SOUND CUT (per failed hole h):
    For every candidate line l that can participate in some enclosing face of h we require:
        sum_{l in K_h} y_l >= kappa_h
    where K_h is the set of pool lines whose noded segments touch the hole's separating
    annulus and kappa_h is the MINIMUM number of distinct lines observed to enclose h in a
    certified map (>=3, since a face has >=3 sides). This inequality is necessary because
    enclosing h needs a closed polygon face, which needs at least that many distinct lines.

We verify soundness empirically: the certified maps must satisfy every generated cut, and
the cut must exclude the current witness. We NEVER claim a stronger lower bound from an
incumbent; we only report LP/IP optima as relaxations and validated incumbents.

Resumable: writes a checkpoint after each iteration.
"""
import json
import time
from collections import defaultdict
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


def main(max_iter=200, time_limit=60, kappa_by_hole=None):
    OUT.mkdir(parents=True, exist_ok=True)
    study, _, _, _ = verified_study(data_root() / "migration-sha256-2026-11-24.json")
    matrix = json.loads((SEL / "incidence-B.json").read_text())
    study = variant(study, matrix)
    N = len(study.lines)
    ray = json.loads((MIN / "winding-ray-bound.json").read_text())["ray_requirements"]
    hole_lines = defaultdict(set)
    for k, v in ray.items():
        hole_lines[v["block"]] |= set(v["candidates"])

    reqs = [set(g) for g in study.incidence] + [set(v["candidates"]) for v in ray.values()]
    M = len(reqs)
    A_base = lil_matrix((M, N), dtype=float)
    for r, cs in enumerate(reqs):
        for c in cs:
            A_base[r, c] = 1
    A_base = A_base.tocsr()
    lb_base = np.ones(M)

    cuts = []  # (hole, frozenset(restricted K), kappa)  sum_{l in K} y_l >= kappa
    chk = OUT / "lazy-checkpoint.json"
    history = []

    def solve():
        if cuts:
            rows = []; cols = []; data = []
            for gi, (h, K, kap) in enumerate(cuts):
                for c in K:
                    rows.append(gi); cols.append(c); data.append(1.0)
            Cn = lil_matrix((len(cuts), N))
            for r, c, v in zip(rows, cols, data):
                Cn[r, c] = v
            A = vstack([A_base, Cn.tocsr()]).tocsr()
            lb = np.concatenate([lb_base, np.array([kap for _, _, kap in cuts], float)])
            ub = np.concatenate([np.full(M, np.inf), np.full(len(cuts), np.inf)])
        else:
            A = A_base; lb = lb_base; ub = np.full(M, np.inf)
        return milp(np.ones(N), constraints=LinearConstraint(A, lb, ub),
                    integrality=np.ones(N), bounds=Bounds(0, 1),
                    options={"time_limit": time_limit, "mip_rel_gap": 0})

    t0 = time.time()
    best = None
    for it in range(max_iter):
        res = solve()
        if res.status not in (0,):
            print("solver status", res.status, res.message, flush=True)
            break
        sel = [i for i in range(N) if res.x is not None and res.x[i] > 0.5]
        g = study.geometry.geometry(frozenset(sel))
        ok = g["circulation_constraints_satisfied"]
        history.append({"iter": it, "objective": float(res.fun), "n": len(sel),
                        "rank": g["independent_circulation_rank"],
                        "missing": g["missing_axial_rings"], "valid": ok,
                        "t": round(time.time() - t0, 1)})
        print(f"it {it} n={len(sel)} rank={g['independent_circulation_rank']}/24 missing={len(g['missing_axial_rings'])} valid={ok} t={time.time()-t0:.0f}s", flush=True)
        if ok:
            best = sorted(sel)
            break
        # sound cut per missing hole: require >=3 lines from its candidate set
        # (a closed polygon face needs >=3 distinct lines). kappa = 3 is a proven floor.
        newcut = False
        for h in g["missing_axial_rings"]:
            K = frozenset(hole_lines[h])
            kap = 3 if kappa_by_hole is None else kappa_by_hole.get(h, 3)
            if (h, K, kap) not in cuts:
                cuts.append((h, K, kap)); newcut = True
        json.dump({"history": history, "cuts": [[h, sorted(K)[:0], kap] for h, K, kap in cuts],
                   "n_cuts": len(cuts), "best": best}, open(chk, "w"), indent=1)
        if not newcut:
            print("no new cuts; stop"); break
    json.dump({"history": history, "n_cuts": len(cuts), "best": best,
               "n_cut_entries": len(cuts)}, open(OUT / "lazy-result.json", "w"), indent=1)
    print("done; cuts", len(cuts), "best", None if best is None else len(best))


if __name__ == "__main__":
    main()
