"""Supplementary diagnostic: min-axial-depth angular cost vs unconstrained min angular cost.

Uses the SAME isovist access (J(p,l) visible intervals, finite events) and directed angular
network as the main experiment. For each ordered doorway pair computes:
  1. minAxial  = fewest changes between distinct axial lines (each line change = 1; subdivision of
                 the same line = 0).
  2. lexicost  = min total angle among all routes achieving minAxial (lexicographic (transitions, angle)).
  3. freeAng   = unconstrained min total angular cost.
Both 2 and 3 include departure + arrival access turns. Routes track the axial line id to count
transitions correctly. Returns turn-by-turn audit for representative pairs.
"""
import heapq
import math
from collections import defaultdict

from experiments.kilo.isovist_angular import F, X, unit, ang, pt_on, visible_intervals
from voronoi_app.experimental_visibility import IndexedClearance
from voronoi_app.exact_axial import candidate_graph
from voronoi_app.angular import _intersections, _exact_point
from fractions import Fraction


def build_augmented(P, lines, doorpts, idx, N0=96):
    """Return (out, line_of_node) where out[u]=[(v,unitdir,line_idx)]; node lines tracked.
    Augment each line at candidate intersections and at access events for all doors."""
    n = len(lines)
    G = candidate_graph(lines); edges = list(G.edges())
    lp = [{l.start, l.end} for l in lines]
    for (a, b) in edges:
        for p in _intersections(lines[a].start, lines[a].end, lines[b].start, lines[b].end):
            lp[a].add(p); lp[b].add(p)
    # per door visible intervals + events (endpoints, perpendicular foot, interior intersections)
    door_seeds = []  # per door: list of (line_idx, set(exact point))
    for di in range(len(doorpts)):
        dp = doorpts[di]; seeds = []
        for li in range(n):
            ivs = visible_intervals(idx, dp, lines[li], N0=N0)
            if not ivs:
                continue
            l = lines[li]; d = (l.end[0] - l.start[0], l.end[1] - l.start[1]); L2 = d[0] * d[0] + d[1] * d[1]
            pts = set()
            for (ta, tb) in ivs:
                tf = ((dp[0] - l.start[0]) * d[0] + (dp[1] - l.start[1]) * d[1]) / L2
                cand = {ta, tb}
                if ta <= float(tf) <= tb:
                    cand.add(float(tf))
                for p in lp[li]:
                    pp = float(((p[0] - l.start[0]) * d[0] + (p[1] - l.start[1]) * d[1]) / L2)
                    if ta <= pp <= tb:
                        cand.add(pp)
                for t in cand:
                    x = pt_on(l, t)
                    pts.add((F(x[0]), F(x[1])))
            for p in pts:
                lp[li].add(p)
            seeds.append((li, list(pts)))
        door_seeds.append(seeds)
    out = defaultdict(list)
    for i, l in enumerate(lines):
        d = (l.end[0] - l.start[0], l.end[1] - l.start[1]); L2 = d[0] * d[0] + d[1] * d[1]
        def par(p): return ((p[0] - l.start[0]) * d[0] + (p[1] - l.start[1]) * d[1]) / L2
        pts = sorted(lp[i], key=par); dd = [pts[0]]
        for p in pts[1:]:
            if p != dd[-1]:
                dd.append(p)
        for a, b in zip(dd, dd[1:]):
            u = unit((b[0] - a[0], b[1] - a[1]))
            if u == (0, 0): continue
            out[a].append((b, u, i)); out[b].append((a, (-u[0], -u[1]), i))
    return out, door_seeds


def lex_dijkstra(out, seeds):
    """seeds: dict (node, din, line) -> (transitions, angle). Returns dist and parent for lex (tr,ang)."""
    dist = dict(seeds); parent = {}
    pq = [(tr, an, nd, dd, ln) for (nd, dd, ln), (tr, an) in seeds.items()]
    heapq.heapify(pq)
    while pq:
        tr, an, v, din, line = heapq.heappop(pq)
        if (tr, an) > dist.get((v, din, line), (math.inf, math.inf)):
            continue
        for (w, uvw, wline) in out[v]:
            add = ang(din, uvw)
            nt = tr + (1 if wline != line else 0)
            na = an + add
            key = (w, uvw, wline)
            if (nt, na) < dist.get(key, (math.inf, math.inf)):
                dist[key] = (nt, na); parent[key] = (v, din, line)
                heapq.heappush(pq, (nt, na, w, uvw, wline))
    return dist, parent


def free_dijkstra(out, seeds):
    dist = {k: v[1] for k, v in seeds.items()}  # angle only
    parent = {}
    pq = [(an, nd, dd, ln) for (nd, dd, ln), (tr, an) in seeds.items()]
    heapq.heapify(pq)
    while pq:
        an, v, din, line = heapq.heappop(pq)
        if an > dist.get((v, din, line), math.inf):
            continue
        for (w, uvw, wline) in out[v]:
            na = an + ang(din, uvw)
            key = (w, uvw, wline)
            if na < dist.get(key, math.inf) - 1e-12:
                dist[key] = na; parent[key] = (v, din, line); heapq.heappush(pq, (na, w, uvw, wline))
    return dist, parent


def make_seeds(door_pts, door_seeds, lines, dp):
    seeds = {}
    for (li, pts) in door_seeds:
        l = lines[li]; u = unit((l.end[0] - l.start[0], l.end[1] - l.start[1]))
        for p in pts:
            av = (p[0] - dp[0], p[1] - dp[1])
            if math.hypot(float(av[0]), float(av[1])) < 1e-9:
                cands = [(0.0, u), (0.0, (-u[0], -u[1]))]
            else:
                cands = [(ang(av, u), u), (ang(av, (-u[0], -u[1])), (-u[0], -u[1]))]
            for (c, din) in cands:
                k = (p, din, li)
                if c < seeds.get(k, (math.inf, math.inf))[1]:
                    seeds[k] = (0, c)
    return seeds


def node_dist(dist):
    """Reduce line-keyed dist to (node,din) -> lex-min (tr,an)."""
    nd = {}
    for (v, din, ln), val in dist.items():
        k = (v, din)
        if k not in nd or val < nd[k]:
            nd[k] = val
    return nd


def reduce_lex(nd, door_seeds_q, dq, out):
    best = (math.inf, math.inf)
    for (li, pts) in door_seeds_q:
        for p in pts:
            for (w, uw, wl) in out[p]:
                din = (-uw[0], -uw[1])
                val = nd.get((p, din))
                if val is not None:
                    if isinstance(val, tuple):
                        tr, an = val
                    else:
                        tr, an = 0, val  # float angle (free) - transitions unused here
                    toq = (dq[0] - p[0], dq[1] - p[1])
                    add = 0.0 if math.hypot(float(toq[0]), float(toq[1])) < 1e-9 else ang(din, toq)
                    cand = (tr, an + add)
                    if cand < best:
                        best = cand
    return best



def reconstruct(parent, start_key, end_key):
    """Reconstruct state path from parent map."""
    path = [end_key]; k = end_key
    while k != start_key and k in parent:
        k = parent[k]; path.append(k)
    path.reverse()
    return path


def route_audit(out, seeds, dist, parent, door_seeds_q, dq):
    """Best arrival + reconstruct: returns dict with state path, points, turns breakdown."""
    nd = node_dist(dist) if len(next(iter(next(iter(dist))))) == 3 else dist  # handle both
    best = None; best_state = None; best_pts = None
    for (li, pts) in door_seeds_q:
        for p in pts:
            for (w, uw, wl) in out[p]:
                din = (-uw[0], -uw[1]); key = (p, din, wl)
                if key in dist:
                    val = dist[key]
                    an = val[1] if isinstance(val, tuple) else val
                    toq = (dq[0] - p[0], dq[1] - p[1])
                    add = 0.0 if (toq[0] ** 2 + toq[1] ** 2) ** 0.5 < 1e-9 else ang(din, toq)
                    if best is None or an + add < best:
                        best = an + add; best_state = key; best_pts = (p, din, add)
    return best, best_state, best_pts, parent
