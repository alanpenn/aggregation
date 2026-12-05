"""Canonical Profile C for an extended-terrain case (pilot / full).

Same pipeline as Flat 40: greedy coverage seed (no certified-map seeding) -> exact rank
repair -> deletion under exact validator -> bounded 2-for-1 -> repeat deletion.
"""
import json
import os
import time
import sys

import networkx as nx

from experiments.kilo.canonical_core import case_problem, obstacle_tuples
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.exact_axial import candidate_graph, _segment_graph, greedy_selection
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

OUT = "diagnostics/strict-generalisation/axial-canonical-algorithm-1"


class CaseCtx:
    def __init__(self, name):
        self.name = name
        self.p = case_problem(name)
        self.polys = self.p["polys_cells"]
        topo = self.p["inputs"]["topology"]["topology"]
        self.blocks = topo["occupied_blocks"]
        self.req = topo["required_circulation_rank"]
        self.holes = len(topo["internal_blocks"])
        self.lines = self.p["pool"].candidates
        blocks_int = [b for b in self.blocks if b["kind"] != "boundary"]
        self.cs = CycleSignatures(self.lines, candidate_graph(self.lines), self.polys, blocks_int)

    def rank(self, sel):
        return self.cs.rank(set(sel))

    def feasible(self, sel):
        sel = sorted(sel)
        lines = [self.lines[i] for i in sel]
        cov = set().union(*(self.p["pool"].covers[i] for i in sel)) if sel else set()
        if cov != set(self.p["regions"]):
            return "F1"
        if nx.number_connected_components(_segment_graph(lines)) != 1:
            return "F3"
        if not all(self.p["clearance"].permits_exact(l.start, l.end) for l in lines):
            return "F5"
        w = evaluate_circulation_lines(self.p["polys_cells"], lines, self.blocks, self.p["clearance"])
        if w["independent_circulation_rank"] != self.req or w["lines_crossing_effective_occupied_space"]:
            return "F4"
        return None


def repair(ctx, sel):
    sel = set(sel); r = ctx.rank(sel)
    cands = [i for i in range(len(ctx.lines)) if i not in sel]
    while r < ctx.req and cands:
        best = None; bestr = r
        for c in cands:
            rr = ctx.rank(sel | {c})
            if rr > bestr:
                bestr = rr; best = c
            if rr == ctx.req:
                best = c; break
        if best is None:
            break
        sel.add(best); cands.remove(best); r = ctx.rank(sel)
    return sel, r


def dele(ctx, sel):
    changed = True
    while changed:
        changed = False
        for i in sorted(sel):
            if ctx.feasible(sel - {i}) is None:
                sel = sel - {i}; changed = True; break
    return sel


def two_for_one(ctx, sel, budget=120000):
    sel = set(sel); improved = True; tested = 0
    while improved and tested < budget:
        improved = False
        sl = sorted(sel); cands = [i for i in range(len(ctx.lines)) if i not in sel]
        for a in sl:
            for b in sl:
                if b <= a:
                    continue
                keep = sel - {a, b}
                for c in cands:
                    tested += 1
                    if tested >= budget:
                        break
                    if ctx.rank(keep | {c}) != ctx.req:
                        continue
                    if ctx.feasible(keep | {c}) is None:
                        sel = keep | {c}; improved = True; break
                if improved or tested >= budget:
                    break
            if improved or tested >= budget:
                break
    return sel, tested


def run(name):
    ctx = CaseCtx(name)
    obs = obstacle_tuples(ctx.p)
    t0 = time.time()
    seed, _, _ = greedy_selection(ctx.p["pool"], ctx.p["regions"], ctx.p["accessible"], obs)
    g = time.time() - t0
    seed = set(seed)
    ok0, r0 = None, ctx.rank(seed)
    rep, r = repair(ctx, seed)
    red = dele(ctx, rep)
    ex, tested = two_for_one(ctx, red)
    red2 = dele(ctx, ex)
    reason = ctx.feasible(red2)
    out = {"name": name, "terrain": ctx.p["inputs"]["settlement"]["configuration"].get("terrain_provider"),
           "holes": ctx.holes, "required_rank": ctx.req, "candidates": len(ctx.lines),
           "greedy_initial": len(seed), "greedy_rank": r0, "repaired": len(rep),
           "after_deletion": len(red), "after_two_for_one": len(ex),
           "final_cardinality": len(red2), "feasible": reason is None, "failure": reason,
           "two_for_one_tested": tested, "greedy_seconds": round(g, 1),
           "selection": sorted(red2)}
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or ["flat-40", "ridge-40", "shoulder-40", "twin_peaks-40"]
    store = {}
    path = OUT + "/pilot-results.json"
    if os.path.exists(path):
        store = json.load(open(path))
    for n in names:
        try:
            r = run(n)
            store[n] = r
            json.dump(store, open(path, "w"), indent=1)
            print(n, "final", r["final_cardinality"], "feasible", r["feasible"], "holes", r["holes"], flush=True)
        except Exception as e:
            store[n] = {"error": repr(e)[:160]}; json.dump(store, open(path, "w"), indent=1)
            print("FAIL", n, repr(e)[:160], flush=True)
    print("done", len(names))
