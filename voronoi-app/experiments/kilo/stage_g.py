"""Stage G: robust per-candidate defect classification (endpoint-fold test)."""
import json
from collections import Counter
from fractions import Fraction

from voronoi_app.angular import _cross, _direction, _exact_point, _on_segment
from voronoi_app.axial_generator import _parts
from shapely.geometry import Polygon

from experiments.kilo import _common as C
from experiments.kilo.stage_d import location, prepare_parts

OUT = C.BASE / "open-space-tangent-audit-1"
TOL = Fraction(1, 1000)


def on_union_boundary(point, bodies):
    for part in bodies:
        for ring in (part.exterior, *part.interiors):
            pts = [_exact_point(q) for q in ring.coords]
            for a, b in zip(pts, pts[1:]):
                if (_cross(_direction(a, b), _direction(a, point)) == 0
                        and _on_segment(point, a, b)):
                    return True
    return False


def beyond(point, direction, prepared, sign, scale):
    step = tuple(point[i] + sign * TOL * scale[i] for i in range(2))
    return location(prepared, step)


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    prepared = prepare_parts(union)
    bodies = [p for p in _parts(union) if isinstance(p, Polygon)]
    base = json.loads((OUT / "stageF.json").read_text())
    rows = base["rows"]
    for row in rows:
        line = lines[row["id"]]
        d = _direction(line.start, line.end)
        peak = max(abs(d[0]), abs(d[1]))
        scale = (d[0] / peak, d[1] / peak)
        beyond_start = beyond(line.start, d, prepared, -1, scale)
        beyond_end = beyond(line.end, d, prepared, 1, scale)
        row["ends_on_boundary"] = on_union_boundary(line.start, bodies) or on_union_boundary(line.end, bodies)
        row["folded"] = beyond_start == 1 or beyond_end == 1
        row["start"] = [str(x) for x in line.start]
        row["end"] = [str(x) for x in line.end]
        row["length"] = line.length
        row["sources"] = sorted({s.source for s in line.provenance})
    counts = Counter((r["class"], r["folded"], r["ends_on_boundary"]) for r in rows)
    (OUT / "stageG.json").write_text(json.dumps({"counts": {str(k): v for k, v in counts.items()},
                                                 "rows": rows}, indent=1))
    for k, v in sorted(counts.items()):
        print(k, v)
    excluded = [r for r in rows if r["folded"] or r["class"] in ("boundary-following", "vertex-tangent")]
    print("defective (folded/boundary-following/vertex-tangent):", len(excluded))
    print("clean open-space candidates:", len(rows) - len(excluded))


if __name__ == "__main__":
    main()
