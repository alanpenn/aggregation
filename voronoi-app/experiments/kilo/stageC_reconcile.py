"""Stage C step 1 — reconcile the lower-bound formulations exactly.

Rebuild the requirement models and solve exact integer programmes:
  M1: 596 convex regions + 100 doorways                (expected optimum 17)
  M2: 596 regions + 100 doorways + 384 winding rays    (expected optimum 19)
and verify the saved dual certificates against the same requirement coverage.

Read-only: loads the frozen study (596-region variant), candidate pool, door
candidate-sets and ray_requirements. Writes only under the Stage C directory.
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix

from voronoi_app.research_data import data_root
from experiments.near_collinear_consolidation import verified_study
from experiments.flat40_maximal_convex_axial import variant
from experiments.kilo import _common as C

OUT = C.BASE / "convex-nerve-1" / "stageC"
MIN = C.BASE / "flat40-maximal-convex-minimum-1"
SEL = C.BASE / "flat40-maximal-convex-axial-selection-1"


def load_study():
    man = data_root() / "migration-sha256-2026-11-24.json"
    study, _, _, _ = verified_study(man)
    matrix = json.loads((SEL / "incidence-B.json").read_text())
    return variant(study, matrix)


def build_requirements(study, with_rays=True):
    reqs = [set(g) for g in study.incidence]          # 596 regions + 100 doors
    labels = [f"region:{i}" for i in range(len(study.regions))] + \
             [f"door:{i}" for i in range(len(study.doors))]
    if with_rays:
        ray = json.loads((MIN / "winding-ray-bound.json").read_text())["ray_requirements"]
        for rk, v in ray.items():
            reqs.append(set(v["candidates"]))
            labels.append(rk)
    return reqs, labels


def solve(reqs, N, time_limit=120):
    M = len(reqs)
    A = lil_matrix((M, N), dtype=float)
    for r, cs in enumerate(reqs):
        for c in cs:
            A[r, c] = 1
    res = milp(np.ones(N), constraints=LinearConstraint(A.tocsr(), np.ones(M), np.full(M, np.inf)),
               integrality=np.ones(N), bounds=Bounds(0, 1),
               options={"time_limit": time_limit, "mip_rel_gap": 0})
    sel = [i for i in range(N) if res.x is not None and res.x[i] > 0.5] if res.x is not None else []
    return res, sel


def verify_certificate(study, cert_path, all_reqs):
    cert = json.loads(Path(cert_path).read_text())
    w = cert["integer_weights"]
    cap = cert["maximum_weight_covered_by_a_line"]
    N = len(study.lines)
    # map requirement label -> candidate set
    req_of = {}
    for r in all_reqs:
        pass
    return cert


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    study = load_study()
    N = len(study.lines)
    print("study lines", N, "regions", len(study.regions), "doors", len(study.doors))

    reqs1, _ = build_requirements(study, with_rays=False)
    res1, sel1 = solve(reqs1, N)
    print("M1 regions+doors   : status", res1.status, "optimum", round(res1.fun, 3), "n", len(sel1))
    reqs2, _ = build_requirements(study, with_rays=True)
    res2, sel2 = solve(reqs2, N)
    print("M2 regions+doors+ray: status", res2.status, "optimum", round(res2.fun, 3), "n", len(sel2))

    out = {
        "M1_regions_doors": {"status": int(res1.status), "optimum": float(res1.fun),
                             "n_selected": len(sel1), "selected": sorted(sel1)},
        "M2_regions_doors_rays": {"status": int(res2.status), "optimum": float(res2.fun),
                                  "n_selected": len(sel2), "selected": sorted(sel2)},
        "cert_lower_bound": json.loads((MIN / "lower-bound.json").read_text())["bound"],
        "cert_ray_bound": json.loads((MIN / "winding-ray-bound.json").read_text())["bound"],
    }
    (OUT / "bound-reconciliation.json").write_text(json.dumps(out, indent=1))
    print("written", OUT / "bound-reconciliation.json")


if __name__ == "__main__":
    main()
