"""Repaired angular attachment: parent-line-direction arrival/departure.

Fix for the frame/terminal attachment defect: arrival and departure at an access point p on
parent line li use the PARENT-LINE direction ±ld[li] (the actual physical travel direction),
NOT the incidental `inc[p]` edge orientation (which is degenerate/absent at frame-clipped or
terminal endpoints). This makes attachments independent of local noding.
"""
import math
import heapq
from collections import defaultdict


def ang(a, b):
    x = math.atan2(a[1], a[0]); y = math.atan2(b[1], b[0]); d = abs(math.degrees(y - x)) % 360.0
    return min(d, 360.0 - d)


def dijkstra(inc, seeds):
    """seeds: dict (node, dir, line)->cost. Same-line forward 0 / reversal 180 / cross-line angle."""
    dist = dict(seeds); parent = {}
    pq = [(c, nd, dd, ln) for (nd, dd, ln), c in seeds.items()]; heapq.heapify(pq)
    while pq:
        c, v, din, line = heapq.heappop(pq)
        if c > dist.get((v, din, line), math.inf):
            continue
        for (line2, w, uvw) in inc.get(v, []):
            if line2 == line:
                dot = din[0] * uvw[0] + din[1] * uvw[1]
                turn = 0.0 if dot > 0 else 180.0
            else:
                turn = ang(din, uvw)
            nc = c + turn; key = (w, uvw, line2)
            if nc < dist.get(key, math.inf) - 1e-12:
                dist[key] = nc; parent[key] = (v, din, line); heapq.heappush(pq, (nc, w, uvw, line2))
    return dist, parent


def node_line_sense_dist(dist, line_dir):
    """Reduce to (node, line, sign)->min cost, sign=+1 if din·ld[line]>0 else -1.
    Robust to float differences between parent dir and segment dir."""
    nd = {}
    for (v, din, ln), c in dist.items():
        u = line_dir[ln]
        sign = 1 if (din[0]*u[0] + din[1]*u[1]) >= 0 else -1
        k = (v, ln, sign)
        if c < nd.get(k, math.inf):
            nd[k] = c
    return nd


def departure_seeds(door_pt, door_acc, line_dir, inc):
    """Seed the graph's ACTUAL edge states at each access point p (so they are expandable),
    charging the access turn against the SIGNED PARENT-LINE direction (physical), not the
    incidental edge orientation. Each inc[p] edge (li2,w,uvw) on the door's visible line li
    is seeded with din=uvw and cost=angle(sightray, signed_parent_dir_matching_uvw)."""
    seeds = {}
    for (li, ps) in door_acc:
        u = line_dir[li]
        for p in ps:
            av = (p[0] - door_pt[0], p[1] - door_pt[1]); sl = math.hypot(float(av[0]), float(av[1]))
            for (li2, w, uvw) in inc.get(p, []):
                if li2 != li:
                    continue
                # signed parent dir matching this edge's sense
                sign = 1 if (uvw[0]*u[0] + uvw[1]*u[1]) >= 0 else -1
                pdir = u if sign == 1 else (-u[0], -u[1])
                c = 0.0 if sl < 1e-9 else ang(av, pdir)
                k = (p, uvw, li2)
                if c < seeds.get(k, math.inf):
                    seeds[k] = c
    return seeds


def arrival_cost(nd_sense, door_pt, door_acc, line_dir):
    """Arrival matched by (node,line,sign); turn from the signed parent direction to sight ray."""
    best = math.inf
    for (li, ps) in door_acc:
        u = line_dir[li]
        for p in ps:
            toq = (door_pt[0] - p[0], door_pt[1] - p[1]); sl = math.hypot(float(toq[0]), float(toq[1]))
            for sign in (1, -1):
                c = nd_sense.get((p, li, sign))
                if c is None:
                    continue
                din = u if sign == 1 else (-u[0], -u[1])
                add = 0.0 if sl < 1e-9 else ang(din, toq)
                v = c + add
                if v < best:
                    best = v
    return best
