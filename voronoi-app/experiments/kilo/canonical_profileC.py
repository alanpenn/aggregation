"""Canonical Profile C for corrected Flat 40 (honest pipeline).

Deterministic seed = greedy_coverage (no certified-map seeding) -> exact rank repair to
required rank -> redundancy deletion under exact validator -> bounded 2-for-1 reduction.
Caches the rank-feasible seed. Reports each stage and the final certified cardinality.
"""
import json
import os
import pickle
import time

from experiments.kilo.canonical_core import canonical_problem_corrected_flat40, certify, obstacle_tuples
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.exact_axial import candidate_graph, _segment_graph
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.batch_methods import _settlement
from voronoi_app.region_incidence_angular import positive_interior
import networkx as nx

OUT = "diagnostics/strict-generalisation/axial-canonical-algorithm-1"


class Ctx:
    def __init__(self):
        self.p = canonical_problem_corrected_flat40()
        self.polys, _, _ = _settlement(self.p["inputs"])
        self.blocks = self.p["inputs"]["topology"]["topology"]["occupied_blocks"]
        self.req = len([b for b in self.blocks if b["kind"] != "boundary"])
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
        w = evaluate_circulation_lines(self.polys, lines, self.blocks, self.p["clearance"])
        if w["independent_circulation_rank"] != self.req or w["lines_crossing_effective_occupied_space"]:
            return "F4"
        return None


def repair_rank(ctx, sel):
    sel = set(sel)
    r = ctx.rank(sel)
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


def delete(ctx, sel):
    changed = True
    while changed:
        changed = False
        for i in sorted(sel):
            if ctx.feasible(sel - {i}) is None:
                sel = sel - {i}; changed = True; break
    return sel


def two_for_one(ctx, sel, budget=200000):
    """Bounded 2-for-1 with exact rank prefilter + full certification."""
    sel = set(sel)
    improved = True
    tested = 0
    while improved and tested < budget:
        improved = False
        sel_list = sorted(sel)
        cands = [i for i in range(len(ctx.lines)) if i not in sel]
        for a in sel_list:
            for b in sel_list:
                if b <= a:
                    continue
                keep = sel - {a, b}
                for c in cands:
                    tested += 1
                    if ctx.rank(keep | {c}) != ctx.req:
                        continue
                    if ctx.feasible(keep | {c}) is None:
                        sel = keep | {c}
                        improved = True
                        break
                if improved:
                    break
            if improved:
                break
    return sel, tested


def main():
    ctx = Ctx()
    seed = set(pickle.load(open(OUT + "/greedy-selection.pkl", "rb")))
    greedy_n = len(seed)
    repaired, r = repair_rank(ctx, seed)
    rep_n = len(repaired)
    print("greedy", greedy_n, "-> repaired rank", r, "lines", rep_n, flush=True)
    red = delete(ctx, repaired)
    print("after deletion", len(red), flush=True)
    ex, tested = two_for_one(ctx, red)
    print("after 2-for-1", len(ex), "tested", tested, flush=True)
    red2 = delete(ctx, ex)
    reason = ctx.feasible(red2)
    result = {"profile": "C", "greedy_initial": greedy_n, "repaired_cardinality": rep_n,
              "after_deletion": len(red), "after_two_for_one": len(ex),
              "final_cardinality": len(red2), "final_feasible": reason is None,
              "final_failure": reason, "two_for_one_tested": tested,
              "selection": sorted(red2)}
    json.dump(result, open(OUT + "/flat40-benchmark.json", "w"), indent=1)
    print("FINAL", result, flush=True)


if __name__ == "__main__":
    main()
