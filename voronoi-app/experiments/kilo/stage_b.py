"""Stage B: per-key vertex contact analysis for boundary-touching candidates."""
import json
import math
from collections import Counter
from fractions import Fraction

from voronoi_app.angular import _cross, _direction, _exact_point, _on_segment

from experiments.kilo import _common as C
from experiments.kilo.contact import _ring_locations

OUT = C.BASE / "open-space-tangent-audit-1"


def on_line(line, p):
    return _cross(_direction(line.start, line.end), _direction(line.start, p)) == 0


def param(line, p):
    d = _direction(line.start, line.end)
    ax = 0 if d[0] else 1
    return (p[ax] - line.start[ax]) / d[ax]


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    stage = json.loads((OUT / "stageA.json").read_text())
    index = {r["id"]: r for r in stage["rows"]}

    # vertex -> [ (oid, prev, next, ring) ]
    vertex_incidence = {}
    for oid, poly in occupied.items():
        for ring in (poly.exterior, *poly.interiors):
            pts = [_exact_point(p) for p in ring.coords[:-1]]
            for i, p in enumerate(pts):
                vertex_incidence.setdefault(p, []).append(
                    (oid, pts[i - 1], pts[(i + 1) % len(pts)]))

    def convexity(w):
        oid, prev, vertex, foll = w[0], w[1], w[1], w[2]
        return None

    results = []
    category = Counter()
    for line in lines:
        row = index[line.line_id]
        if row["tag"] == "free":
            continue
        # occupied components (per building) incident to this line via support or touch
        on = [p for p in vertex_incidence if on_line(line, p) and
              any(oid in set(row["contact_oids"]) | set(row["support_runs"] and []) for oid, *_ in [vertex_incidence[p][0]])]
        # relevant vertices: those whose at least one incident obstacle touches the line
        contact = set(row["contact_oids"])
        line_verts = []
        for p, inc in vertex_incidence.items():
            if not on_line(line, p):
                continue
            oids = {i[0] for i in inc}
            # contact_oids holds support oids only for ring lines; recompute touching obstacles
            line_verts.append(p)
        # For every polygon that touches the line (support or point) we know from segment relations,
        # but we only stored support oids. Recompute precise touching obstacles cheaply:
        touching = set()
        for oid, poly in occupied.items():
            if point_on_boundary(line, poly):
                touching.add(oid)
        # candidate vertices on line
        verts = sorted((p for p in line_verts if any(any(o == t for o in [i[0] for i in vertex_incidence[p]]) for t in touching)), key=lambda p: param(line, p))
        keys = []
        for p in verts:
            inc = vertex_incidence[p]
            oids = sorted({i[0] for i in inc})
            keys.append({
                "point": [str(p[0]), str(p[1])],
                "t": str(param(line, p)),
                "oids": oids,
                "interior": _ring_locations(poly_of(occupied, oids[0]), p) if _point_strict_inside_any(occupied, p) else "boundary",
                "is_endpoint": p == line.start or p == line.end,
            })
        cat = classify_contacts(line, keys, touching)
        category[cat] += 1
        if row["tag"] in ("vertex-tangent",):
            results.append({"id": line.line_id, "tag": row["tag"], "category": cat, "keys": keys})
        else:
            results.append({"id": line.line_id, "tag": row["tag"], "category": cat,
                            "nkeys": len(keys)})
    (OUT / "stageB.json").write_text(json.dumps({"categories": dict(category), "rows": results}, indent=1))
    print("categories", dict(category))


def poly_of(occupied, oid):
    return occupied[oid]


def _point_strict_inside_any(occupied, p):
    return any(_ring_locations(poly, p) == "inside" for poly in occupied.values())


def point_on_boundary(line, poly):
    for ring in (poly.exterior, *poly.interiors):
        pts = [_exact_point(q) for q in ring.coords]
        for a, b in zip(pts, pts[1:]):
            if on_line_segment(a, b, line.start, line.end):
                return True
            # point tangency at a vertex
    for ring in (poly.exterior, *poly.interiors):
        pts = [_exact_point(q) for q in ring.coords[:-1]]
        for p in pts:
            if on_line(line, p) and min(line.start[0], line.end[0]) <= p[0] <= max(line.start[0], line.end[0]) \
               and min(line.start[1], line.end[1]) <= p[1] <= max(line.start[1], line.end[1]):
                return True
    return False


def on_line_segment(a, b, s, e):
    d = _direction(a, b)
    if d[0] == 0 and d[1] == 0:
        return False
    if _cross(d, _direction(s, a)) != 0:
        return False
    sd = _direction(s, e)
    return _cross(d, sd) == 0 and _overlap(a, b, s, e)


def _overlap(a, b, s, e):
    ax = 0 if a[0] != b[0] else 1
    lo = max(min(a[ax], b[ax]), min(s[ax], e[ax]))
    hi = min(max(a[ax], b[ax]), max(s[ax], e[ax]))
    return lo < hi


def classify_contacts(line, keys, touching):
    if not keys:
        return "no-vertex"
    shared = [k for k in keys if len(k["oids"]) >= 2]
    endpoint = [k for k in keys if k["is_endpoint"]]
    if shared:
        return "shared-vertex"
    if len(keys) == 2 and all(not k["is_endpoint"] for k in keys):
        return "follows-edge"
    return "isolated-vertex"


if __name__ == "__main__":
    main()
