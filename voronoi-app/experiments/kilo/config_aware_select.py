"""V1/V2 deterministic configuration-aware selectors + shared reduction.

Construction is greedy with lexicographic marginal priorities (no depth conflated with count):
  V1 (rank-aware):   cover > doorway > rank-gain > component-join > -length (prefer long)
  V2 (config-aware): cover > doorway > rank-gain > component-join > axial-graph-degree-gain >
                     doorway-service-gain > -length
After construction: exact rank repair (if needed), single-line deletion, bounded 2-for-1,
repeat deletion. Full independent certification (F1-F5 incl authoritative F2). No 28-map seeding.
"""
import json
import time
import networkx as nx

from experiments.kilo.config_aware_core import AuthProblem
from voronoi_app.exact_axial import _segment_graph
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

OUT = "diagnostics/strict-generalisation/axial-configuration-aware-selection-1"


class Sel:
    def __init__(self, P):
        self.P = P

    def feasible(self, sel):
        P = self.P
        cov = set().union(*(P.cand_regions[i] for i in sel)) if sel else set()
        if len(cov) != len(P.regions):
            return "F1"
        if len(P.visible_doors(sel)) != len(P.doors):
            return "F2"
        lines = [P.lines[i] for i in sel]
        if nx.number_connected_components(_segment_graph(lines)) != 1:
            return "F3"
        w = evaluate_circulation_lines(P.polygons, lines, [b for b in P.inputs["topology"]["topology"]["occupied_blocks"]], P.clear)
        if w["independent_circulation_rank"] != P.required or w["lines_crossing_effective_occupied_space"]:
            return "F4"
        if not all(P.clear.permits_exact(l.start, l.end) for l in lines):
            return "F5"
        return None

    def construct(self, variant):
        P = self.P
        sel = set()
        covered = set(); served = set()
        # candidate ordering: deterministic ascending
        pool = list(range(len(P.lines)))
        comps = 0

        def seg_components(s):
            lines = [P.lines[i] for i in sorted(s)]
            return nx.number_connected_components(_segment_graph(lines)) if len(s) > 1 else len(s)

        cur_rank = P.rank(sel) if sel else 0
        TOPN = 30
        while len(covered) < len(P.regions) or len(served) < len(P.doors):
            # cheap pre-rank by (newcov,newdoor,length) to bound expensive rank/comp calls
            prelim = []
            for c in pool:
                if c in sel:
                    continue
                newcov = len(P.cand_regions[c] - covered)
                newdoor = len(P.cand_doors[c] - served)
                if newcov == 0 and newdoor == 0:
                    continue
                prelim.append((newcov, newdoor, float(P.lines[c].length), c))
            prelim.sort(reverse=True)
            if variant in ("V1r", "V2r"):
                # keep a broad shortlist so rank-forming (possibly low-coverage) lines remain eligible
                shortlist = [c for *_, c in prelim[:TOPN]] + [c for *_, c in prelim[-10:]]
            else:
                shortlist = [c for *_, c in prelim[:TOPN]]
            cur_comp = seg_components(sel) if len(sel) > 1 else (1 if sel else 0)
            best = None; bestkey = None
            for c in shortlist:
                newcov = len(P.cand_regions[c] - covered)
                newdoor = len(P.cand_doors[c] - served)
                rgain = P.rank(sel | {c}) - cur_rank
                nc = seg_components(sel | {c})
                joins = (cur_comp - nc + 1) if len(sel) > 0 else 0
                length = float(P.lines[c].length)
                if variant == "V1":
                    key = (newcov, newdoor, rgain, joins, length)
                elif variant == "V1r":
                    key = (rgain, newcov, newdoor, joins, length)
                elif variant == "V2r":
                    gdeg = sum(1 for j in sel if _intersects(P, c, j))
                    key = (rgain, gdeg, newcov, newdoor, joins, length)
                elif variant == "V3":
                    # centrality-first: always prefer max full-pool degree among coverage-positive lines
                    fpdeg = P.graph.degree(c) if hasattr(P, "graph") else 0
                    key = (1 if newcov > 0 else 0, newdoor, fpdeg, newcov, rgain, length)
                else:
                    gdeg = sum(1 for j in sel if _intersects(P, c, j))
                    key = (newcov, newdoor, rgain, joins, gdeg, length)
                if bestkey is None or key > bestkey:
                    bestkey = key; best = c
            if best is None:
                break
            sel.add(best)
            covered |= P.cand_regions[best]
            served |= P.cand_doors[best]
            cur_rank = P.rank(sel)
        return sel

    def repair_rank(self, sel):
        P = self.P; sel = set(sel); r = P.rank(sel)
        cands = [i for i in range(len(P.lines)) if i not in sel]
        while r < P.required and cands:
            best = None; bestr = r
            for c in cands:
                rr = P.rank(sel | {c})
                if rr > bestr:
                    bestr = rr; best = c
                if rr == P.required:
                    best = c; break
            if best is None:
                break
            sel.add(best); cands.remove(best); r = P.rank(sel)
        return sel, r

    def connect(self, sel):
        P = self.P; sel = set(sel)
        # ensure single segment component; add connecting lines greedily
        while nx.number_connected_components(_segment_graph([P.lines[i] for i in sorted(sel)])) != 1:
            comps = list(nx.connected_components(_segment_graph([P.lines[i] for i in sorted(sel)])))
            # pick a line bridging the two largest comps (share nodes) else arbitrary
            best = None
            for c in range(len(P.lines)):
                if c in sel:
                    continue
                t = seg_components_with(P, sel | {c})
                if best is None or t < best[0]:
                    best = (t, c)
            if best is None:
                break
            sel.add(best[1])
        return sel

    def dele(self, sel):
        changed = True
        while changed:
            changed = False
            for i in sorted(sel):
                if self.feasible(sel - {i}) is None:
                    sel = sel - {i}; changed = True; break
        return sel

    def two_for_one(self, sel, budget=120000):
        sel = set(sel); tested = 0; improved = True
        while improved and tested < budget:
            improved = False
            sl = sorted(sel); cands = [i for i in range(len(self.P.lines)) if i not in sel]
            for a in sl:
                for b in sl:
                    if b <= a:
                        continue
                    keep = sel - {a, b}
                    for c in cands:
                        tested += 1
                        if tested >= budget:
                            break
                        if self.P.rank(keep | {c}) != self.P.required:
                            continue
                        if self.feasible(keep | {c}) is None:
                            sel = keep | {c}; improved = True; break
                    if improved or tested >= budget:
                        break
                if improved or tested >= budget:
                    break
        return sel, tested


def seg_components_with(P, s):
    if len(s) < 2:
        return len(s)
    return nx.number_connected_components(_segment_graph([P.lines[i] for i in sorted(s)]))


def _intersects(P, a, b):
    from voronoi_app.angular import _intersections
    la, lb = P.lines[a], P.lines[b]
    return bool(_intersections(la.start, la.end, lb.start, lb.end))
