"""Stage I: final consolidated counts. region_location = Shapely signed-area sign."""
import json
import math
from collections import Counter
from fractions import Fraction

from voronoi_app.angular import _cross, _direction, _exact_point, _on_segment, _intersections
from voronoi_app.axial_generator import _parts
from shapely.geometry import Polygon

from experiments.kilo import _common as C
from experiments.kilo.stage_a import ring_edges
from experiments.kilo.stage_h import blocked_extent, prepare_with_bounds
from experiments.kilo.stage_d import segment_graph

OUT = C.BASE / "open-space-tangent-audit-1"


def union_vertices(union):
    vertices = set()
    for part in _parts(union):
        if isinstance(part, Polygon):
            for ring in (part.exterior, *part.interiors):
                vertices.update(_exact_point(p) for p in ring.coords[:-1])
    return vertices


def supported_run(line, holes):
    d = _direction(line.start, line.end)
    axis = 0 if d[0] else 1
    spans = []
    for a, b in holes:
        e = _direction(a, b)
        if e[0] == 0 and e[1] == 0:
            continue
        if _cross(e, _direction(line.start, a)) == 0 and _cross(e, d) == 0:
            ta = (a[axis] - line.start[axis]) / d[axis]
            tb = (b[axis] - line.start[axis]) / d[axis]
            lo, hi = max(Fraction(0), min(ta, tb)), min(Fraction(1), max(ta, tb))
            if lo < hi:
                spans.append((lo, hi))
    spans.sort()
    total = 0.0
    for lo, hi in spans:
        total += (hi - lo) * math.hypot(float(d[0]), float(d[1]))
    return total


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    holes = ring_edges(accessible)
    verts = union_vertices(union)
    prepared = prepare_with_bounds(union)
    counter = Counter()
    folded = []
    following = []
    vertex = []
    for line in lines:
        d = _direction(line.start, line.end)
        peak = max(abs(d[0]), abs(d[1]))
        scale = (d[0] / peak, d[1] / peak)
        support = supported_run(line, holes) > 1e-9
        longest = max(blocked_extent(line.start, -1, scale, prepared),
                      blocked_extent(line.end, 1, scale, prepared))
        if longest >= 0.05:
            folded.append(line.line_id)
            continue
        on_line_vertices = [p for p in verts
                            if _cross(d, _direction(line.start, p)) == 0
                            and _on_segment(p, line.start, line.end)]
        interior_vertex = any(p != line.start and p != line.end for p in on_line_vertices)
        if support and len(on_line_vertices) >= 2 and all(
                p == line.start or p == line.end for p in on_line_vertices):
            following.append(line.line_id)
            counter["D following"] += 1
        elif support:
            counter["B separating"] += 1
        elif on_line_vertices:
            vertex.append(line.line_id)
            counter["C vertex"] += 1
        else:
            counter["A open"] += 1
    # shared joints at an occupied vertex in each map
    map_counts = {}
    for label in ("29-H", "29-S", "31-H"):
        ids, _ = C.selected(label)
        ids = sorted(ids)
        joints = []
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                pts = _intersections(lines[ids[i]].start, lines[ids[i]].end,
                                     lines[ids[j]].start, lines[ids[j]].end)
                for p in pts:
                    if p in verts:
                        joints.append((ids[i], ids[j], [str(x) for x in p]))
        g = segment_graph(lines, set(ids))
        map_counts[label] = {"joints_at_occupied_vertex": joints,
                             "ids": ids}
    summary = {
        "lines": len(lines),
        "counts": dict(counter),
        "folded": folded,
        "following_ids": following,
        "vertex_ids": vertex,
        "union_vertices": len(verts),
        "maps": map_counts,
    }
    (OUT / "stageI.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "maps"}, indent=1))
    for label, row in map_counts.items():
        print(label, "joints-at-occupied-vertex:", row["joints_at_occupied_vertex"])


if __name__ == "__main__":
    main()
