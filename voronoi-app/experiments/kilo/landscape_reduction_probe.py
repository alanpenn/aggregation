"""Stage F — bounded two-for-one reduction probe from selected alternative 28-line maps.

For each of a small set of structurally distinct / promising certified 28-line maps
(lowest doorway mean, lowest global mean depth, shortest length, largest symmetric
difference from base), run a bounded two-for-one reduction search (remove 2, add 1 ->
27 lines), using the exact fast rank screen + full certification. This tests whether
any alternative admits a 27-line reduction the base does not.

Bounded: removed pairs from the map's winding-nonessential lines (rank loss <=1 on
deletion), added candidates from the 150 all-hole pool. Read-only.
"""
import json
import itertools
from collections import defaultdict

import networkx as nx

from experiments.kilo.landscape_ctx import Context, SEL28, EXP
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import _segment_graph


def winding_nonessential(ctx, sel):
    """Lines whose single deletion loses <=1 circulation rank (loop contributors)."""
    out = []
    for i in sel:
        S = [j for j in sel if j != i]
        w = evaluate_circulation_lines(ctx.ck["polygons"], [ctx.pool[j] for j in S],
                                       ctx.ck["blocks"], ctx.ck["clear"])
        if 24 - w["independent_circulation_rank"] <= 1:
            out.append(i)
    return out


def probe(ctx, sel, added_pool, max_comb=400000):
    region_by = defaultdict(set)
    for i in sel:
        for k in ctx.cand_regions.get(i, set()):
            region_by[k].add(i)
    door_by = defaultdict(set)
    for i in sel:
        for o in ctx.cand_doors.get(i, set()):
            door_by[o].add(i)
    sset = set(sel)
    noness = winding_nonessential(ctx, sel)
    pairs = list(itertools.combinations(noness, 2))
    n = 0
    rej = {"cov": 0, "door": 0, "rank": 0, "full": 0}
    feasible = []
    for (a, b) in pairs:
        keep = sset - {a, b}
        need_reg = {k for k, v in region_by.items() if v <= {a, b}}
        need_door = {o for o, v in door_by.items() if v <= {a, b}}
        for c in added_pool:
            if c in sset:
                continue
            n += 1
            if need_reg and not need_reg <= ctx.cand_regions.get(c, set()):
                rej["cov"] += 1; continue
            if need_door and not need_door <= ctx.cand_doors.get(c, set()):
                rej["door"] += 1; continue
            ns = keep | {c}
            if ctx.screen_rank(ns) != 24:
                rej["rank"] += 1; continue
            ok, why = ctx.certify(ns)
            if not ok:
                rej["full"] += 1; continue
            feasible.append(sorted(ns))
            if len(feasible) >= 1:
                return {"tested": n, "rejections": rej, "feasible_27": feasible[:5], "stopped": "first found"}
            if n >= max_comb:
                return {"tested": n, "rejections": rej, "feasible_27": [], "stopped": "max_comb"}
    return {"tested": n, "rejections": rej, "feasible_27": feasible, "stopped": "exhausted nonessential-pair scope"}


def all_hole_pool(ctx):
    from voronoi_app.research_data import data_root  # noqa
    import os
    base = EXP.parents[0]
    # winding-ray file lives in the minimum experiment dir
    ray_path = EXP.parent / "flat40-maximal-convex-minimum-1" / "winding-ray-bound.json"
    ray = json.loads(ray_path.read_text())["ray_requirements"]
    hc = defaultdict(set)
    for k, v in ray.items():
        hc[v["block"]] |= set(v["candidates"])
    ch = defaultdict(set)
    for h, cset in hc.items():
        for c in cset:
            ch[c].add(h)
    return [c for c in range(len(ctx.pool)) if len(ch[c]) == 24]


def main():
    ctx = Context()
    cfg = {tuple(r["ids"]): r for r in json.loads((EXP / "configurational-comparison.json").read_text())}
    base = tuple(SEL28)
    picks = {"base": base,
             "best_doorway": min(cfg, key=lambda t: cfg[t]["doorway_mean"]),
             "best_global_md": min(cfg, key=lambda t: cfg[t]["global_mean_depth"]),
             "shortest": min(cfg, key=lambda t: cfg[t]["total_length"]),
             "max_symdiff": max(cfg, key=lambda t: len(set(t) ^ set(base)))}
    # unique
    uniq = {}
    for name, t in picks.items():
        uniq.setdefault(t, []).append(name)
    added_pool = all_hole_pool(ctx)
    print("added pool", len(added_pool), "probing", len(uniq), "distinct maps", flush=True)
    out = {"added_pool_size": len(added_pool), "probes": {}}
    for t, names in uniq.items():
        r = probe(ctx, list(t), added_pool, max_comb=300000)
        out["probes"]["+".join(names)] = {"ids": list(t), **r}
        (EXP / "reduction-probes.json").write_text(json.dumps(out, indent=1))
        print("probe", names, "tested", r["tested"], "stopped", r["stopped"],
              "found27", len(r["feasible_27"]), flush=True)
    print("done")


if __name__ == "__main__":
    main()
