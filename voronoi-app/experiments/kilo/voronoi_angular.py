"""Continuous Voronoi-cell angular access model.

Access interval I(p,l) = l ∩ V_p (convex unoccupied cell). For a departure from p joining line l
at x in I(p,l) travelling direction σ: access-turn = angle(x-p, σ). We reduce the continuous
optimisation to a finite exact event set (interval endpoints, perpendicular foot of p on l, and
axial intersection points inside I(p,l)) — see route-nesting-proof.md.

Angular network: noded directed segment states; straight=0, turn=|dtheta|, reversal=180.

D_theta(p,q) computed by: (departure) seed each direction-state at each access event point with
access-turn cost, then Dijkstra over directed states; (arrival) add angle(incoming_dir, q - y) for
event points y in I(q,·) on the arrival line.
"""
import heapq
import math
from collections import defaultdict
from fractions import Fraction

from voronoi_app.angular import _intersections, _exact_point


def _ang(d1, d2):
    a = math.atan2(d1[1], d1[0]); b = math.atan2(d2[1], d2[0])
    d = abs(math.degrees(b - a)) % 360.0
    return min(d, 360.0 - d)


def _unit(d):
    L = math.hypot(float(d[0]), float(d[1]))
    return (float(d[0]) / L, float(d[1]) / L) if L else (0.0, 0.0)


def build_directed(lines, edges=None):
    """Return (nodes sorted, out[u]=list of (v,unitdir,length), point_to_node). Splits at intersections."""
    n = len(lines)
    line_pts = []
    for l in lines:
        line_pts.append({l.start, l.end})
    pairs = edges if edges is not None else [(i, j) for i in range(n) for j in range(i + 1, n)]
    for (i, j) in pairs:
        for p in _intersections(lines[i].start, lines[i].end, lines[j].start, lines[j].end):
            line_pts[i].add(p); line_pts[j].add(p)
    out = defaultdict(list)
    for i, l in enumerate(lines):
        d = (l.end[0] - l.start[0], l.end[1] - l.start[1])
        L2 = d[0] * d[0] + d[1] * d[1]
        def param(p):
            return ((p[0] - l.start[0]) * d[0] + (p[1] - l.start[1]) * d[1]) / L2
        pts = sorted(line_pts[i], key=param)
        dedup = [pts[0]]
        for p in pts[1:]:
            if p != dedup[-1]:
                dedup.append(p)
        for a, b in zip(dedup, dedup[1:]):
            dd = (b[0] - a[0], b[1] - a[1])
            u = _unit(dd)
            if u == (0.0, 0.0):
                continue
            out[a].append((b, u))
            out[b].append((a, (-u[0], -u[1])))
    return out


def events_on_interval(p_pt, line, lo, hi, interior_pts):
    """Finite event points (as fractions t in [lo,hi]) where access-turn may be extremal."""
    d = (line.end[0] - line.start[0], line.end[1] - line.start[1])
    L2 = d[0] * d[0] + d[1] * d[1]
    ev = {lo, hi}
    # perpendicular foot param
    tf = ((p_pt[0] - line.start[0]) * d[0] + (p_pt[1] - line.start[1]) * d[1]) / L2
    if lo <= tf <= hi:
        ev.add(tf)
    for t in interior_pts:
        if lo <= t <= hi:
            ev.add(t)
    return sorted(ev)


def point_at(line, t):
    return (line.start[0] + t * (line.end[0] - line.start[0]),
            line.start[1] + t * (line.end[1] - line.start[1]))


def angular_departure_seeds(out, door_pt, line, intervals_t, interior_pts_by_line):
    """For a door and a line with interior interval [lo,hi] (t params), return list of
    (node, cost) seeds where cost = min access-turn to arrive at that node at 0 network cost.
    Seeding a node requires associating the access point with a graph node: we seed the graph
    node equal to the nearest event point that IS a graph node (endpoint/intersection), else we
    split the line at the event point. To avoid ad-hoc splits, we seed at graph nodes that fall in
    the interval AND at interval endpoints projected to nearest node. (Discrete node seeding.)"""
    seeds = []
    for t in events_on_interval(door_pt, line, intervals_t[0], intervals_t[1], interior_pts_by_line):
        x = point_at(line, t)
        # direction along line (both ways); seed arriving direction = line direction
        u = _unit((line.end[0] - line.start[0], line.end[1] - line.start[1]))
        access_vec = (x[0] - door_pt[0], x[1] - door_pt[1])
        if math.hypot(float(access_vec[0]), float(access_vec[1])) < 1e-9:
            # door on line: zero access, both directions free
            seeds.append((x, 0.0)); seeds.append((x, 0.0))
        else:
            seeds.append((x, _ang(access_vec, u)))    # travel + direction
            seeds.append((x, _ang(access_vec, (-u[0], -u[1]))))
    return seeds
