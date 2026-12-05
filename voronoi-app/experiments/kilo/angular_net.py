"""Node-only angular segment network (network-only definition) for lower-bound computation.

Builds a noded segment graph from a set of axial lines: each line is split at its genuine
accessible intersections; nodes = intersection/endpoint vertices; directed states = (segment,
travel direction). Straight-through continuation costs 0; a turn costs the absolute angle;
reversal costs 180. A doorway's access states are the directed segment-states whose segment
lies on a line positively traversing a doorway-associated region (network-only, selection-
INDEPENDENT when built on the full pool). Network-only angular depth = min accumulated turn.

This is the ONLY angular measure claimed as a rigorous lower bound (monotone under adding lines).
"""
import heapq
import math
from collections import defaultdict
from fractions import Fraction

from voronoi_app.angular import _intersections, _exact_point


def _angle(din, dout):
    a = math.atan2(din[1], din[0]); b = math.atan2(dout[1], dout[0])
    d = abs(math.degrees(b - a)) % 360.0
    return min(d, 360.0 - d)


def build_network(lines, edges=None, region_planes_inc=None):
    """lines: list of ExactCandidate. Returns:
       nodes: dict keyed by exact point -> list of incident directed-state ids
       states: list of (u, v, dirvec) directed segment states
       seg_states(u,v): states from u to v
    Also returns endpoint coords for each line to compute splits."""
    # 1. collect intersection parameters per line
    n = len(lines)
    # points per line: endpoints + intersection points, as ordered list of exact points
    line_pts = []
    for i, l in enumerate(lines):
        pts = {l.start, l.end}
        line_pts.append(pts)
    # intersections over provided edge list (or all pairs if none)
    pairs = edges if edges is not None else [(i,j) for i in range(n) for j in range(i+1,n)]
    for (i, j) in pairs:
        inter = _intersections(lines[i].start, lines[i].end, lines[j].start, lines[j].end)
        if inter:
            for p in inter:
                line_pts[i].add(p); line_pts[j].add(p)
    # 2. order points along each line, create directed segment states between consecutive points
    adj = defaultdict(list)  # node -> list of (neighbor, unit_dir, length)
    def key(p): return p
    for i, l in enumerate(lines):
        d = (l.end[0] - l.start[0], l.end[1] - l.start[1])
        L2 = d[0] * d[0] + d[1] * d[1]
        def param(p):
            return ((p[0] - l.start[0]) * d[0] + (p[1] - l.start[1]) * d[1]) / L2
        pts = sorted(line_pts[i], key=param)
        pts = [pts[0]] + [p for k, p in enumerate(pts[1:], 1) if p != pts[k - 1]]
        for a, b in zip(pts, pts[1:]):
            dd = (b[0] - a[0], b[1] - a[1])
            L = math.hypot(float(dd[0]), float(dd[1]))
            if L == 0:
                continue
            u = (float(dd[0]) / L, float(dd[1]) / L)
            adj[a].append((b, u, L))
            adj[b].append((a, (-u[0], -u[1]), L))
    return adj, line_pts


def node_min_cost(out, adj, src_states):
    """Dijkstra over directed states; return min cost to ARRIVE at each node over all incoming dirs.
    src_states: iterable of (u,v) with direction defined by edge u->v; start cost 0 (network-only)."""
    INF = float("inf")
    dist = {}
    pq = []
    # build direction lookup
    def dir_uv(u, v):
        for (w, uw) in out[u]:
            if w == v:
                return uw
        return None
    for (u, v) in src_states:
        uv = dir_uv(u, v)
        if uv is None:
            continue
        st = (v, uv)
        if dist.get(st, INF) > 0:
            dist[st] = 0.0; heapq.heappush(pq, (0.0, v, uv))
    while pq:
        c, v, din = heapq.heappop(pq)
        if c > dist.get((v, din), INF):
            continue
        for (w, uvw) in out[v]:
            nc = c + _angle(din, uvw)
            st = (w, uvw)
            if nc < dist.get(st, INF) - 1e-12:
                dist[st] = nc; heapq.heappush(pq, (nc, w, uvw))
    nodecost = {}
    for (v, din), c in dist.items():
        if c < nodecost.get(v, INF):
            nodecost[v] = c
    return nodecost


def angular_depth_matrix(lines, door_states, access_node_sets, edges=None):
    """Returns n_doors x n_doors network-only angular depth (inf if unreachable)."""
    adj, _ = build_network(lines, edges=edges)
    from collections import defaultdict
    out = defaultdict(list)
    for u, lst in adj.items():
        for (v, uv, L) in lst:
            out[u].append((v, uv))
    INF = float("inf")
    D = len(door_states)
    M = [[INF] * D for _ in range(D)]
    for di in range(D):
        if not door_states[di]:
            continue
        nodecost = node_min_cost(out, adj, door_states[di])
        for qi in range(D):
            if qi == di:
                M[di][qi] = 0.0
                continue
            best = INF
            for nd in access_node_sets[qi]:
                c = nodecost.get(nd, INF)
                if c < best:
                    best = c
            M[di][qi] = best
    return M
