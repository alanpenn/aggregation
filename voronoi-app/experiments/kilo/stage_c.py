"""Stage C: exact reachability of the two full-following candidates."""
import json
import math
from collections import deque
from fractions import Fraction

from voronoi_app.angular import _cross, _direction, _exact_point
from voronoi_app.axial_generator import _parts
from shapely.geometry import Polygon

from experiments.kilo import _common as C


def ring_vertex_adjacency(accessible):
    """Adjacency of accessible-boundary vertices along boundary edges."""
    adj = {}
    edges = set()
    for part in _parts(accessible):
        if not isinstance(part, Polygon):
            continue
        for ring in (part.exterior, *part.interiors):
            pts = [_exact_point(p) for p in ring.coords[:-1]]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                adj.setdefault(a, set()).add(b)
                adj.setdefault(b, set()).add(a)
                edges.add(frozenset((a, b)))
    return adj, edges


def edge_key(a, b):
    return frozenset((tuple(a), tuple(b)))


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    stage = json.loads((C.BASE / "open-space-tangent-audit-1/stageA.json").read_text())
    adj, edges = ring_vertex_adjacency(accessible)
    following = [r for r in stage["rows"] if r["tag"] == "boundary-following"]
    report = []
    for row in following:
        lid = row["id"]
        line = lines[lid]
        d = _direction(line.start, line.end)
        axis = 0 if d[0] else 1
        # ordered vertices on the line within its span (endpoints included)
        verts = sorted((p for p in adj if
                        _cross(d, _direction(line.start, p)) == 0 and
                        min(line.start[axis], line.end[axis]) <= p[axis] <= max(line.start[axis], line.end[axis])),
                       key=lambda p: (p[axis] - line.start[axis]) / d[axis])
        # the line's own boundary edges (ring edges collinear with the line and inside span)
        own = {edge_key(a, b) for a in verts for b in adj[a]
               if _cross(d, _direction(a, b)) == 0 and b in set(verts)}
        start, end = line.start, line.end
        # BFS from start geometry avoiding line's own edges
        seen = {start: []}
        queue = deque([start])
        parent = {start: None}
        while queue:
            node = queue.popleft()
            for nb in adj.get(node, ()):
                if edge_key(node, nb) in own:
                    continue
                if nb not in parent:
                    parent[nb] = node
                    queue.append(nb)
        reachable = end in parent
        # flag: does some path enter opposite side? measure path length vs chord
        path_len = 0.0
        if reachable:
            n = end
            length = 0.0
            while parent[n] is not None:
                p = parent[n]
                length += math.hypot(float(n[0] - p[0]), float(n[1] - p[1]))
                n = p
            path_len = length
        chord = line.length
        report.append({
            "id": lid,
            "length": chord,
            "start": [str(x) for x in start],
            "end": [str(x) for x in end],
            "own_edge_count": len(own),
            "connected_around": reachable,
            "detour_length": path_len,
        })
    blocked = [r for r in report if not r["connected_around"]]
    detour = [r for r in report if r["connected_around"] and r["detour_length"] > r["length"] + 1e-9]
    print("full-following candidates", len(report))
    print("  serves genuine connection (around-free):", len(detour))
    print("  cannot serve connection (blocked):", len(blocked))
    for r in blocked:
        print("   BLOCKED", r["id"], round(r["length"], 3), r["start"], r["end"])
    for r in detour:
        print("   CO-LOCATED", r["id"], round(r["length"], 3), "detour", round(r["detour_length"], 3))
    (C.BASE / "open-space-tangent-audit-1/stageC.json").write_text(json.dumps(
        {"report": report}, indent=1))


if __name__ == "__main__":
    main()
