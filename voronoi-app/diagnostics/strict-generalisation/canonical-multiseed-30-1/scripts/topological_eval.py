"""Topological (unit line-change) evaluator for canonical selections.

Reuses the validated axial-topological-pareto-1 conventions:
  * internal axial mean depth  = mean ordered shortest distance over the selected
    axial-line intersection graph (candidate_graph finite edges);
  * fixed-doorway global mean depth = mean shortest line-change depth over the 4,950
    unordered doorway pairs, doorway attaching at zero cost to any selected line with
    positive-interior incidence on an incident region (established cand_doors).
This module only adapts it to the exact canonical problem (no coverage recompute, no
corrected-visibility recompute, no angular metric).
"""
from collections import deque
from itertools import combinations


def axial_adjacency(P, sel):
    sel = set(sel)
    adj = {i: set() for i in sel}
    for i, j in P.graph.edges:
        if i in sel and j in sel:
            adj[i].add(j)
            adj[j].add(i)
    return adj


def md_internal(adj):
    nodes = list(adj)
    if len(nodes) < 2:
        return 0.0
    total = cnt = 0
    for src in nodes:
        dist = {src: 0}
        q = deque([src])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        for t in nodes:
            if t != src and t in dist:
                total += dist[t]
                cnt += 1
    return total / cnt if cnt else float("nan")


def door_distances(P, adj):
    """dist_from[door][line] = line changes from door's accessible selected lines."""
    sel = set(adj)
    out = []
    for di in range(len(P.doors)):
        srcs = [i for i in sel if di in P.cand_doors[i]]
        dist = {s: 0 for s in srcs}
        q = deque(srcs)
        while q:
            u = q.popleft()
            for v in adj.get(u, ()):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        out.append(dist)
    return out


def md_doorway(P, adj, dist_from=None):
    dist_from = dist_from or door_distances(P, adj)
    vals, unreach = [], 0
    for a, b in combinations(range(len(P.doors)), 2):
        da, db = dist_from[a], dist_from[b]
        best = None
        for line, va in da.items():
            vb = db.get(line)
            if vb is not None and (best is None or va + vb < best):
                best = va + vb
        if best is None:
            unreach += 1
        else:
            vals.append(best)
    n = len(vals)
    vals.sort()
    return {"mean": sum(vals) / n if n else float("nan"),
            "median": vals[n // 2] if n else None,
            "max": max(vals) if vals else None,
            "n_pairs": n, "unreachable": unreach,
            "distribution": _dist(vals)}


def _dist(vals):
    d = {}
    for v in vals:
        d[v] = d.get(v, 0) + 1
    return d


def evaluate(P, sel):
    adj = axial_adjacency(P, sel)
    df = door_distances(P, adj)
    md = md_doorway(P, adj, df)
    return {"n_lines": len(set(sel)), "md_internal": md_internal(adj),
            "md_doorway": md["mean"], "md_doorway_median": md["median"],
            "md_doorway_max": md["max"], "md_doorway_pairs": md["n_pairs"],
            "md_doorway_unreachable": md["unreachable"],
            "md_doorway_distribution": md["distribution"]}
