"""Synthetic minimal F1-F5 problem for unit-testing the lexicographic optimiser without
relying on the 30 empirical settlements.

A tiny problem exposes exactly the duck-typed interface the optimiser needs:
lines, regions, doors, required rank, cand_regions, cand_doors, clear.permits_exact,
graph.edges, rank(sel), polygons, inputs, lines[i].length/.line_id/.start/.end.
The rank is modelled as a simple linear-algebra GF(2) rank over per-line signatures.
"""
import numpy as np


class _Line:
    def __init__(self, i, length, signature, blocked=False):
        self.line_id = i
        self.length = float(length)
        self.start = (1.0, float(i) if blocked else -1.0)  # blocked lines carry i>=0 start y
        self.end = (1.0 + float(i), 0.0)
        self.signature = signature


class _Clear:
    def __init__(self, blocked_ids):
        self._blocked = set(blocked_ids)

    def permits_exact(self, a, b):
        # a blocked line has start = (1.0, line_id>=0); permitted lines have start y = -1.0
        return a[1] < 0.0


class _Graph:
    def __init__(self, edges):
        self.edges = edges


class FakeProblem:
    """Small exact-semantics F1-F5 problem. Feasibility = F1 regions covered, F2 doors covered,
    F3 connected (segment graph == candidate graph adjacency), F4 rank == required, F5 clear."""

    def __init__(self, n_lines, region_inc, door_inc, adj_edges, signatures, required,
                 clear_ok=None, lengths=None):
        clear_ok = clear_ok if clear_ok is not None else [True] * n_lines
        self._clear_ok = clear_ok
        self.lines = [_Line(i, 1.0 if lengths is None else lengths[i], signatures[i],
                            blocked=not clear_ok[i])
                      for i in range(n_lines)]
        self.regions = {r: None for r in range(max((max(s) for s in region_inc), default=-1) + 1)}
        self.doors = {d: None for d in range(max((max(s) for s in door_inc), default=-1) + 1)}
        self.cand_regions = [set(s) for s in region_inc]
        self.cand_doors = [set(s) for s in door_inc]
        self.clear = _Clear([i for i in range(n_lines) if not clear_ok[i]])
        self.graph = _Graph(adj_edges)
        self.required = required
        self._signatures = signatures
        self.polygons = []
        self.inputs = {"topology": {"topology": {"occupied_blocks": []}}}

    def rank(self, sel):
        sigs = [self._signatures[i] for i in sel]
        if not sigs:
            return 0
        M = np.array(sigs, dtype=np.int8)
        rows = [r.copy() for r in M]
        rank = 0
        n = len(rows)
        m = M.shape[1]
        for col in range(m):
            piv = None
            for r in range(rank, n):
                if rows[r][col] == 1:
                    piv = r
                    break
            if piv is None:
                continue
            rows[rank], rows[piv] = rows[piv], rows[rank]
            for r in range(n):
                if r != rank and rows[r][col] == 1:
                    rows[r] = rows[r] ^ rows[rank]
            rank += 1
        return rank


class FakeCertifier:
    """Authoritative until-satisfied certificate matching the optimiser's fast filter exactly."""

    def __init__(self, P):
        self.P = P

    def evaluate(self, P, sel, **fps):
        sel = sorted(set(int(i) for i in sel))
        covered = set().union(*(P.cand_regions[i] for i in sel)) if sel else set()
        served = set().union(*(P.cand_doors[i] for i in sel)) if sel else set()
        f1 = covered == set(P.regions)
        f2 = served == set(P.doors)
        f3 = self._connected(P, sel)
        rank = P.rank(sel)
        f4 = rank == P.required
        f5 = all(P.clear.permits_exact(P.lines[i].start, P.lines[i].end) for i in sel)
        v = {"F1": f1, "F2": f2, "F3": f3, "F4": f4, "F5": f5}
        return {"feasible": all(v.values()), "verdicts": v, "measured_winding_rank": rank,
                "required_winding_rank": P.required, "selected_ids": sel,
                "n_selected": len(sel), "fingerprints": {"exact_convex_region_set": "fake"}}

    def _connected(self, P, sel):
        if not sel:
            return False
        sel = set(sel)
        adj = {i: set() for i in sel}
        for i, j in P.graph.edges:
            if i in sel and j in sel:
                adj[i].add(j); adj[j].add(i)
        start = min(sel)
        seen = {start}
        stack = [start]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v); stack.append(v)
        return len(seen) == len(sel)


class FakeTopo:
    """Doorway-depth evaluator on the fake problem: mean shortest-line-change depth over all
    unordered door pairs, door attaching at zero to any served line (mirrors topological_eval)."""

    def __init__(self, P):
        self.P = P

    def evaluate(self, P, sel):
        sel = set(sel)
        adj = {i: set() for i in sel}
        for i, j in P.graph.edges:
            if i in sel and j in sel:
                adj[i].add(j); adj[j].add(i)
        dist_from = []
        for d in range(len(P.doors)):
            srcs = [i for i in sel if d in P.cand_doors[i]]
            dist = {s: 0 for s in srcs}
            q = list(srcs)
            while q:
                u = q.pop(0)
                for v in adj[u]:
                    if v not in dist:
                        dist[v] = dist[u] + 1
                        q.append(v)
            dist_from.append(dist)
        vals = []
        n = len(P.doors)
        for a in range(n):
            for b in range(a + 1, n):
                best = None
                for line, va in dist_from[a].items():
                    vb = dist_from[b].get(line)
                    if vb is not None and (best is None or va + vb < best):
                        best = va + vb
                if best is not None:
                    vals.append(best)
        mean = sum(vals) / len(vals) if vals else float("inf")
        return {"md_doorway": mean, "n_lines": len(sel), "md_internal": 0.0,
                "md_doorway_distribution": {}}
