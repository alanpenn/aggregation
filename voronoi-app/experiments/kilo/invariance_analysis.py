"""Analysis for the configurational-invariance experiment.

Consumes axial-graph-measures.json and doorway-depth-matrices.json (380 maps) and
reference maps (29-H, 29-S, 31-H). Produces:
  summary-statistics.json, doorway stability, equivalence-classes.json,
  geometric-configurational-comparison.json, choice-robustness.json,
  reference-cardinality.json.
Also computes convex-region depth on a representative sample (convex-depth-analysis.json).
"""
import json
from collections import Counter, defaultdict
from statistics import mean, pstdev, median

import numpy as np
import networkx as nx

from experiments.kilo.landscape_ctx import Context, SEL28, EXP
from experiments.kilo.invariance_common import (
    mean_depths, inverse_md, conventional_integration, choice,
    doorway_visibility, region_visibility, depth_matrix_from_sets,
)
from experiments.kilo import _common as C
from voronoi_app.exact_axial import candidate_graph

OUT = EXP.parent / "axial-configurational-invariance-1"


def load():
    meas = json.load(open(OUT / "axial-graph-measures.json"))
    door = json.load(open(OUT / "doorway-depth-matrices.json"))
    return meas, door


def matrix_stats(M, ref=None):
    n = len(M)
    vals = [M[i][j] for i in range(n) for j in range(n) if i != j]
    d = {"mean": float(np.mean(vals)), "median": float(np.median(vals)), "max": int(max(vals)),
         "min": int(min(vals)), "distribution": dict(Counter(int(v) for v in vals))}
    if ref is not None:
        diffs = []
        same = deeper = shallower = 0
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                a, b = ref[i][j], M[i][j]
                diffs.append(b - a)
                if b == a:
                    same += 1
                elif b > a:
                    deeper += 1
                else:
                    shallower += 1
        diffs = np.array(diffs)
        d.update({"same": same, "deeper": deeper, "shallower": shallower,
                  "mean_abs_diff": float(np.mean(np.abs(diffs))),
                  "rms_diff": float(np.sqrt(np.mean(diffs ** 2))),
                  "max_abs_diff": int(np.max(np.abs(diffs))),
                  "max_increase": int(diffs.max()), "max_decrease": int(diffs.min())})
    return d


def main():
    ctx = Context()
    meas, door = load()
    keys = list(meas)
    base_key = next(k for k in keys if meas[k]["is_base"])
    base_M = door[base_key]
    base_ids = set(meas[base_key]["ids"])

    # ---- global distributions
    def dist(field):
        v = [meas[k][field] for k in keys]
        return {"mean": mean(v), "median": median(v), "std": pstdev(v), "min": min(v), "max": max(v)}
    globals_ = {
        "n_maps": len(keys),
        "global_md": dist("global_md"),
        "mean_integration_RRA": dist("mean_integration_RRA"),
        "mean_choice_norm": dist("mean_choice_norm"),
        "max_choice_norm": dist("max_choice_norm"),
        "total_length": dist("total_length"),
        "edges": dist("edges"),
    }
    # fixed-doorway mean depth distribution
    dm = [matrix_stats(door[k])["mean"] for k in keys]
    globals_["fixed_doorway_mean"] = {"mean": mean(dm), "median": median(dm), "std": pstdev(dm),
                                      "min": min(dm), "max": max(dm)}
    json.dump(globals_, open(OUT / "summary-statistics.json", "w"), indent=1)
    print("globals:", {k: (round(v["std"], 4) if isinstance(v, dict) and "std" in v else v) for k, v in globals_.items() if k != "n_maps"}, flush=True)

    # ---- pairwise doorway stability vs base
    stab = {}
    identical_maps = []
    for k in keys:
        if k == base_key:
            continue
        st = matrix_stats(door[k], base_M)
        stab[k] = st
        if st["same"] == 9900:
            identical_maps.append(k)
    json.dump({"per_map": stab,
               "n_maps": len(stab),
               "n_identical_doorway_matrix": len(identical_maps),
               "identical_map_keys": identical_maps},
              open(OUT / "doorway-stability.json", "w"))
    print("identical doorway matrices to base:", len(identical_maps), flush=True)

    # ---- equivalence classes
    # E3 graph isomorphism: canonical via networkx isomorphism on candidate_graph
    def graph_of(sel):
        return candidate_graph([ctx.pool[i] for i in sel])
    # group by a graph invariant signature (degree sequence + edges) then exact iso within groups
    sig = defaultdict(list)
    for k in keys:
        g = graph_of(meas[k]["ids"])
        ds = tuple(sorted(d for _, d in g.degree()))
        sig[(g.number_of_edges(), ds)].append(k)
    iso_classes = []
    for (ne, ds), group in sig.items():
        unassigned = list(group)
        while unassigned:
            seed = unassigned[0]
            gs = graph_of(meas[seed]["ids"])
            cls = [seed]
            rest = []
            for other in unassigned[1:]:
                if nx.is_isomorphic(gs, graph_of(meas[other]["ids"])):
                    cls.append(other)
                else:
                    rest.append(other)
            unassigned = rest
            iso_classes.append(cls)
    # E4 identical depth multiset
    def depth_multiset(k):
        M = door[k]
        return tuple(sorted(M[i][j] for i in range(len(M)) for j in range(len(M)) if i != j))
    e4 = defaultdict(list)
    for k in keys:
        e4[depth_multiset(k)].append(k)
    # E5 identical labelled matrix
    e5 = defaultdict(list)
    for k in keys:
        e5[tuple(tuple(r) for r in door[k])].append(k)
    eq = {
        "E1_cardinality": len(keys),
        "E2_geometric_certified": len(keys),
        "E3_graph_isomorphism": {"n_classes": len(iso_classes),
                                 "sizes": sorted((len(c) for c in iso_classes), reverse=True)},
        "E4_identical_depth_multiset": {"n_classes": len(e4),
                                        "sizes": sorted((len(v) for v in e4.values()), reverse=True)},
        "E5_identical_labelled_matrix": {"n_classes": len(e5),
                                         "sizes": sorted((len(v) for v in e5.values()), reverse=True),
                                         "n_maps_in_nontrivial_classes": sum(len(v) for v in e5.values() if len(v) > 1)},
        "E5_class_members_sample": [v for v in e5.values() if len(v) > 1][:3],
        "E3_class_members_sample": [c for c in iso_classes if len(c) > 1][:3],
    }
    json.dump(eq, open(OUT / "equivalence-classes.json", "w"), indent=1)
    print("E3 classes", len(iso_classes), "E5 classes", len(e5), "E5 nontrivial maps",
          eq["E5_identical_labelled_matrix"]["n_maps_in_nontrivial_classes"], flush=True)

    # ---- geometric vs configurational
    gc = []
    for k in keys:
        if k == base_key:
            continue
        ids = set(meas[k]["ids"])
        symdiff = len(ids ^ base_ids)
        st = stab[k]
        gc.append({"key": k, "symdiff": symdiff,
                   "mean_abs_door_diff": st["mean_abs_diff"],
                   "global_md_delta": abs(meas[k]["global_md"] - meas[base_key]["global_md"]),
                   "choice_delta": abs(meas[k]["mean_choice_norm"] - meas[base_key]["mean_choice_norm"])})
    xs = np.array([r["symdiff"] for r in gc])
    ys = np.array([r["mean_abs_door_diff"] for r in gc])
    yr = np.array([r["global_md_delta"] for r in gc])
    yc = np.array([r["choice_delta"] for r in gc])
    def corr(a, b):
        if a.std() == 0 or b.std() == 0:
            return None
        return float(np.corrcoef(a, b)[0, 1])
    gcc = {"n_pairs": len(gc),
           "corr_symdiff_vs_doorwaydiff": corr(xs, ys),
           "corr_symdiff_vs_globalmd": corr(xs, yr),
           "corr_symdiff_vs_choice": corr(xs, yc),
           "note": "dependence from shared baseline and local-exchange construction; not iid",
           "per_map": gc}
    json.dump(gcc, open(OUT / "geometric-configurational-comparison.json", "w"), indent=1)
    print("corr symdiff/door", gcc["corr_symdiff_vs_doorwaydiff"],
          "symdiff/md", gcc["corr_symdiff_vs_globalmd"],
          "symdiff/choice", gcc["corr_symdiff_vs_choice"], flush=True)

    # ---- choice robustness on retained lines (Spearman-like rank corr of choice on shared IDs)
    def shared_choice_corr(k):
        ids_a = meas[base_key]["choice_norm"]
        ids_b = meas[k]["choice_norm"]
        shared = [c for c in ids_a if c in ids_b]
        if len(shared) < 3:
            return None
        a = np.array([ids_a[c] for c in shared]); b = np.array([ids_b[c] for c in shared])
        if a.std() == 0 or b.std() == 0:
            return None
        return float(np.corrcoef(a, b)[0, 1])
    choice_corrs = {k: shared_choice_corr(k) for k in keys if k != base_key}
    valid = [v for v in choice_corrs.values() if v is not None]
    # top-choice line identity stability: does the max-choice line stay the same?
    base_top = max(meas[base_key]["choice_norm"], key=meas[base_key]["choice_norm"].get)
    top_same = sum(1 for k in keys if max(meas[k]["choice_norm"], key=meas[k]["choice_norm"].get) == base_top) if False else None
    # use candidate id of top choice per map
    def top_choice_id(k):
        cn = meas[k]["choice_norm"]
        return max(cn, key=cn.get)
    tops = [top_choice_id(k) for k in keys]
    cr = {"mean_shared_choice_corr": float(np.mean(valid)) if valid else None,
          "min_shared_choice_corr": float(np.min(valid)) if valid else None,
          "top_choice_id_counts": dict(Counter(tops)),
          "note": "shared-choice correlation on identical candidate IDs; top-choice stability by ID"}
    json.dump(cr, open(OUT / "choice-robustness.json", "w"), indent=1)
    print("choice mean shared corr", cr["mean_shared_choice_corr"], "top-choice IDs", len(cr["top_choice_id_counts"]), flush=True)

    # ---- reference cardinalities
    refs = {}
    for lab in ("29-H", "29-S", "31-H"):
        ids, _ = C.selected(lab); ids = sorted(set(ids))
        lines = [ctx.pool[i] for i in ids]
        g = candidate_graph(lines)
        md = mean_depths(g); imd = inverse_md(md); ra, rra, integ = conventional_integration(md)
        vis = doorway_visibility(ctx, lines)
        M = depth_matrix_from_sets(g, vis, len(vis))
        refs[lab] = {"n": g.number_of_nodes(), "edges": g.number_of_edges(),
                     "global_md": float(np.mean(list(md.values()))),
                     "fixed_doorway": matrix_stats(M, base_M) if len(M) == len(base_M) else None,
                     "total_length": float(sum(float(ctx.pool[i].length) for i in ids))}
    # base 28 reference for comparison
    refs["28"] = {"n": 28, "global_md": meas[base_key]["global_md"],
                  "fixed_doorway": matrix_stats(base_M, base_M), "total_length": meas[base_key]["total_length"]}
    json.dump(refs, open(OUT / "reference-cardinality.json", "w"), indent=1)
    print("reference cardinalities done", flush=True)

    # ---- convex-region depth (representative sample of 12 maps to bound runtime)
    import random
    random.seed(40)
    sample = [base_key] + random.sample([k for k in keys if k != base_key], 11)
    base_regionsets = None
    region_rows = {}
    region_depth_to_base = {}
    for k in sample:
        lines = [ctx.pool[i] for i in meas[k]["ids"]]
        g = candidate_graph(lines)
        rc = region_visibility(ctx, lines)  # region_key -> set(local indices)
        keysr = list(rc)
        sets = [sorted(rc[r]) for r in keysr]
        # only regions with >=1 covering line
        Mreg = depth_matrix_from_sets(g, sets, len(sets))
        vals = [Mreg[i][j] for i in range(len(sets)) for j in range(len(sets)) if i != j and Mreg[i][j] is not None]
        region_rows[k] = {"n_regions_covered": sum(1 for s in sets if s),
                          "mean_region_depth": float(np.mean(vals)) if vals else None,
                          "n_pairs_reachable": len(vals)}
        region_depth_to_base[k] = Mreg
    json.dump({"sample_keys": sample,
               "per_map": region_rows,
               "note": "596x596 convex-region depth on a 12-map representative sample; "
                       "region incidence via positive-interior (distinct from doorway visibility)"},
              open(OUT / "convex-depth-analysis.json", "w"), indent=1)
    print("convex-region depth sample done", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
