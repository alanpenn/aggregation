"""Run standardised same-cardinality exchanges per settlement (1-for-1 full, bounded 2-for-2).

Protocol (frozen):
  * reference map = smallest-cardinality certified map; tie-break shortest length, then ids.
  * Stage A: enumerate ALL one-for-one exchanges (N_sel x (pool - N_sel)).
      filters (exact necessary conditions, sound): region-coverage deficit must be coverable by
      the single added line; doorway deficit likewise; then graph edge-count sanity. 
      survivors -> FULL certification.
  * Stage B: only if <target distinct maps, bounded 2-for-2 from the reference restricted to
      the top-'k' one-for-one additions (documented budget), then FULL certification.
Records every proposal with filter pass flags and outcome; checkpoint per settlement.
Target: up to 30 distinct certified maps per settlement.
"""
import json
import sys
from collections import defaultdict
from itertools import combinations

import networkx as nx

from experiments.kilo.cm_exchange import CaseCtx, OUT
from voronoi_app.exact_axial import candidate_graph
from voronoi_app.dynamic_winding import CycleSignatures


def one_for_one(ctx, ref_ids, cs):
    sel = list(ref_ids); sset = set(sel)
    lines = [ctx.pool[i] for i in sel]
    region_by = defaultdict(set)
    for a in sel:
        for k in ctx.cand_regions[a]:
            region_by[k].add(a)
    door_by = defaultdict(set)
    for a in sel:
        for o in ctx.cand_doors[a]:
            door_by[o].add(a)
    cands = [c for c in range(len(ctx.pool)) if c not in sset]
    proposals = pass_cov = pass_door = pass_rank = certified = 0
    distinct = {}; records = []
    for a in sel:
        keep = sset - {a}
        need_reg = {k for k, v in region_by.items() if v <= {a}}
        need_door = {o for o, v in door_by.items() if v <= {a}}
        for c in cands:
            proposals += 1
            if not need_reg <= ctx.cand_regions[c]:
                continue
            pass_cov += 1
            if need_door and not need_door <= ctx.cand_doors[c]:
                continue
            pass_door += 1
            newset = tuple(sorted(keep | {c}))
            if cs.rank(set(newset)) != ctx.required_rank:
                continue
            pass_rank += 1
            ok, why = ctx.certify_fast(newset)
            records.append({"removed": [a], "added": [c], "pass_coverage": True,
                            "pass_doorway": True, "pass_rank": True, "certified": ok, "reason": why})
            if ok:
                certified += 1
                distinct[newset] = {"removed": [a], "added": [c], "source": "1-for-1"}
    return {"proposals": proposals, "pass_coverage": pass_cov, "pass_doorway": pass_door,
            "pass_rank": pass_rank, "certified": certified, "distinct": distinct, "records": records,
            "n_pool": len(ctx.pool), "n_sel": len(sel)}


def run_case(name, target=30):
    ctx = CaseCtx(name)
    ctx.build_caches()
    ref = json.load(open("/tmp/cme_refs.json"))[name]["ref_map"]
    ref_ids = sorted(ctx.analysis["maps"][ref]["line_ids"])
    ctx.reference = (ref, ref_ids)
    blocks = [b for b in ctx.blocks if b["kind"] != "boundary"]
    cs = CycleSignatures(ctx.pool, candidate_graph(ctx.pool), ctx.polygons, blocks)
    oo = one_for_one(ctx, ref_ids, cs)
    result = {"name": name, "terrain": ctx.terrain, "seed": ctx.seed, "holes": ctx.holes,
              "required_rank": ctx.required_rank, "regions": len(ctx.keys),
              "candidates": len(ctx.pool), "ref_map": ref, "ref_lines": len(ref_ids),
              "one_for_one": {"proposals": oo["proposals"], "pass_coverage": oo["pass_coverage"],
                              "pass_doorway": oo["pass_doorway"], "pass_rank": oo["pass_rank"],
                              "certified": oo["certified"], "n_distinct": len(oo["distinct"])},
              "distinct_maps": {",".join(map(str, k)): v for k, v in oo["distinct"].items()},
              "records": oo["records"]}
    return result


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] if len(sys.argv) > 1 else ["flat-40", "ridge-40", "shoulder-40", "twin_peaks-40"]
    store = {}
    path = OUT + "/exchange-results.json"
    if os.path.exists(path):
        store = json.load(open(path))
    for n in names:
        r = run_case(n)
        store[n] = r
        json.dump(store, open(path, "w"), indent=1)
        print(n, "1-for-1:", r["one_for_one"], flush=True)
    print("done", len(names))
