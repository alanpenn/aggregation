"""Stage F: exact supported and maximally-separating tangent profiles."""
import json
import math
from collections import Counter
from fractions import Fraction

from voronoi_app.angular import _cross, _direction, _exact_point, _ring_location

from experiments.kilo import _common as C
from experiments.kilo.stage_a import ring_edges
from voronoi_app.axial_generator import _parts
from shapely.geometry import Polygon

OUT = C.BASE / "open-space-tangent-audit-1"


def body_points(union):
    pts = []
    for part in _parts(union):
        if not isinstance(part, Polygon):
            continue
        for ring in (part.exterior, *part.interiors):
            pts.extend(_exact_point(p) for p in ring.coords[:-1])
    return pts


def side(body, a, b):
    """+1/-1 if the occupied union lies wholly on one side, 0 if straddled."""
    values = set()
    d = _direction(a, b)
    for p in body:
        c = _cross(d, _direction(a, p))
        if c:
            values.add(1 if c > 0 else -1)
            if len(values) > 1:
                return 0
    return next(iter(values), 0)


def supported_runs(line, edges, axis):
    d = _direction(line.start, line.end)
    spans = []
    for a, b in edges:
        e = _direction(a, b)
        if e[0] == 0 and e[1] == 0:
            continue
        if _cross(d, _direction(line.start, a)) == 0 and _cross(d, e) == 0:
            ta = (a[axis] - line.start[axis]) / d[axis]
            tb = (b[axis] - line.start[axis]) / d[axis]
            lo, hi = max(Fraction(0), min(ta, tb)), min(Fraction(1), max(ta, tb))
            if lo < hi:
                spans.append((lo, hi))
    spans.sort()
    merged = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    stage = {r["id"]: r for r in json.loads((OUT / "stageA.json").read_text())["rows"]}
    body = body_points(union)
    holes = ring_edges(accessible)
    counts = Counter()
    rows = []
    for line in lines:
        d = _direction(line.start, line.end)
        axis = 0 if d[0] else 1
        tag = stage[line.line_id]["tag"]
        runs = supported_runs(line, holes, axis)
        run_len = sum((hi - lo) * math.hypot(float(d[0]), float(d[1])) for lo, hi in runs)
        supported = run_len > 1e-9
        flat = side(body, line.start, line.end)
        if supported:
            # separating tangent: supported run between two accessory bodies, block on one side
            if tag in ("boundary-following",):
                cls = "boundary-following"
            elif not line.start in set(body):
                cls = "separating-tangent"
            else:
                cls = "support-arm"
        else:
            if tag == "vertex-tangent" or (tag in ("boundary-following",)):
                cls = "vertex-tangent" if tag == "vertex-tangent" else "support-arm"
            else:
                cls = "separating-tangent" if flat else "free"
        if tag == "vertex-tangent":
            cls = "vertex-tangent"
        elif tag == "free":
            cls = "separating-tangent" if flat else "free"
        elif cls == "":
            cls = "other"
        counts[cls] += 1
        rows.append({"id": line.line_id, "tag": tag, "class": cls,
                     "supported_len": run_len, "flat": flat})
    print(dict(counts))
    (OUT / "stageF.json").write_text(json.dumps({"counts": dict(counts), "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
