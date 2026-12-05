"""Corrected angular segment routing with exact parent-line identity.

Each noded directed segment carries (parent_line_id, u, v). A route state is
(node, direction, parent_line). Transitions at a node v:
  - continue on SAME parent line forward (toward the other endpoint in the same direction):
    cost 0.
  - switch to a DIFFERENT parent line that genuinely intersects line at v: cost = angle between
    the two parent-line directions (0 if collinear, else |turn|).
  - reversal on the same parent line: cost 180 (only if physically needed).
Node identity is EXACT (Fraction coords from _exact_point); segments of the same parent line are
collinear by construction, so same-line forward is exactly 0 regardless of subdivision.
"""
import heapq
import math
from collections import defaultdict
from fractions import Fraction

from voronoi_app.angular import _intersections, _exact_point


def unit(d):
    L = math.hypot(float(d[0]), float(d[1]))
    return (float(d[0]) / L, float(d[1]) / L) if L else (0.0, 0.0)


def ang(a, b):
    x = math.atan2(a[1], a[0]); y = math.atan2(b[1], b[0]); d = abs(math.degrees(y - x)) % 360.0
    return min(d, 360.0 - d)


def build(lines, edges=None, extra_points_by_line=None):
    """Return structure:
       line_dir[i]  = unit direction of parent line i (start->end)
       segs[(i, a_node, b_node)] exists; we keep per-node incident segments as
       inc[node] = list of (line_id, other_node, dir_from_node)
       collinear-and-intersect validity is intrinsic (segments share the node).
    """
    n = len(lines)
    line_dir = [unit((l.end[0] - l.start[0], l.end[1] - l.start[1])) for l in lines]
    pts = [{l.start, l.end} for l in lines]
    pairs = edges if edges is not None else [(i, j) for i in range(n) for j in range(i + 1, n)]
    for (i, j) in pairs:
        for p in _intersections(lines[i].start, lines[i].end, lines[j].start, lines[j].end):
            pts[i].add(p); pts[j].add(p)
    _snapped = {}
    if extra_points_by_line:
        for i, plist in extra_points_by_line.items():
            existing = list(pts[i])
            l = lines[i]
            d = (l.end[0] - l.start[0], l.end[1] - l.start[1]); L2 = d[0]*d[0] + d[1]*d[1]
            for p in plist:
                pf = (Fraction(p[0]), Fraction(p[1]))
                # 1) exact-node snap within 1e-6
                snap = None
                for q in existing:
                    if abs(float(pf[0]-q[0])) < 1e-6 and abs(float(pf[1]-q[1])) < 1e-6:
                        snap = q; break
                if snap is not None:
                    pts[i].add(snap)
                    _snapped.setdefault(i, set()).add(snap); continue
                # 2) project onto the exact parent line (removes off-line drift), then
                #    snap to an existing node if the projection is within 6e-3 (access boundaries
                #    lie on genuine nodes; this tolerance recovers coarse-isovist endpoints that
                #    belong to a line endpoint/intersection).
                tproj = ((pf[0]-l.start[0])*d[0] + (pf[1]-l.start[1])*d[1]) / L2
                proj = (l.start[0] + tproj*d[0], l.start[1] + tproj*d[1])
                snap = None
                for q in existing:
                    if abs(float(proj[0]-q[0])) < 6e-3 and abs(float(proj[1]-q[1])) < 6e-3:
                        snap = q; break
                final = snap if snap is not None else proj
                pts[i].add(final)
                _snapped.setdefault(i, set()).add(final)
    inc = defaultdict(list)  # node -> list of (line_id, other_node, dir_from_node_to_other)
    for i, l in enumerate(lines):
        d = (l.end[0] - l.start[0], l.end[1] - l.start[1]); L2 = d[0] * d[0] + d[1] * d[1]
        def par(p): return ((p[0] - l.start[0]) * d[0] + (p[1] - l.start[1]) * d[1]) / L2
        ps = sorted(pts[i], key=par); dd = [ps[0]]
        for p in ps[1:]:
            if p != dd[-1]:
                dd.append(p)
        for a, b in zip(dd, dd[1:]):
            if a == b:
                continue
            u = unit((b[0] - a[0], b[1] - a[1]))
            if u == (0.0, 0.0):
                continue
            inc[a].append((i, b, u)); inc[b].append((i, a, (-u[0], -u[1])))
    # drop duplicate edges (same line, same endpoints) and self-loops
    for node in list(inc.keys()):
        seen = set(); clean = []
        for (ln, w, u) in inc[node]:
            if w == node:
                continue
            k = (ln, w)
            if k in seen:
                continue
            seen.add(k); clean.append((ln, w, u))
        inc[node] = clean
    return line_dir, inc, pts, {i: list(s) for i, s in _snapped.items()}


def dijkstra(inc, line_dir, seeds):
    """seeds: dict (node, dir, line) -> cost. Transitions:
       same line forward: cost 0; different line at shared node: parent-direction turn;
       reversal same line: 180."""
    dist = dict(seeds); parent = {}
    pq = [(c, nd, dd, ln) for (nd, dd, ln), c in seeds.items()]; heapq.heapify(pq)
    while pq:
        c, v, din, line = heapq.heappop(pq)
        if c > dist.get((v, din, line), math.inf):
            continue
        for (line2, w, uvw) in inc[v]:
            if line2 == line:
                # same parent line: forward (collinear) or reversal
                # forward if uvw aligns with din (dot>0), reversal if opposite
                dot = din[0] * uvw[0] + din[1] * uvw[1]
                turn = 0.0 if dot > 0 else 180.0
            else:
                # different parent line at genuine intersection: turn between parent line dirs
                # use travel direction: incoming din vs outgoing uvw (uvw is along parent line2)
                turn = ang(din, uvw)
            nc = c + turn; key = (w, uvw, line2)
            if nc < dist.get(key, math.inf) - 1e-12:
                dist[key] = nc; parent[key] = (v, din, line); heapq.heappush(pq, (nc, w, uvw, line2))
    return dist, parent


def node_dir_dist(dist):
    nd = {}
    for (v, din, ln), c in dist.items():
        k = (v, din)
        if c < nd.get(k, math.inf):
            nd[k] = c
    return nd
