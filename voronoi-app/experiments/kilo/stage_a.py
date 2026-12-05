"""Stage A: exact boundary-contact profile of each frozen candidate (checkpointed)."""
from collections import Counter
from fractions import Fraction
import json
import math

from voronoi_app.angular import _cross, _direction, _exact_point
from voronoi_app.axial_generator import _parts
from shapely.geometry import Polygon

from experiments.kilo import _common as C
from experiments.kilo.contact import segment_polygon_relations

OUT = C.BASE / "open-space-tangent-audit-1"


def ring_edges(accessible):
    edges = []
    for part in _parts(accessible):
        if not isinstance(part, Polygon):
            continue
        for ring in part.interiors:
            pts = [_exact_point(p) for p in ring.coords]
            edges.extend((a, b) for a, b in zip(pts, pts[1:]))
    return edges


def direction(line):
    return _direction(line.start, line.end)


def supported_runs(line, holes):
    d = direction(line)
    ax = 0 if d[0] else 1
    spans = []
    for a, b in holes:
        e = _direction(a, b)
        if e[0] == 0 and e[1] == 0:
            continue
        if _cross(e, _direction(line.start, a)) == 0 and _cross(e, d) == 0:
            ta = (a[ax] - line.start[ax]) / d[ax]
            tb = (b[ax] - line.start[ax]) / d[ax]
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
    holes = ring_edges(accessible)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    counts = Counter()
    for line in lines:
        length = line.length
        d = direction(line)
        boundary_len = 0.0
        interior = False
        contact_oids = set()
        support_oids = set()
        for oid, poly in occupied.items():
            _, ivs = segment_polygon_relations(line.start, line.end, poly)
            for lo, hi, state in ivs:
                if state == "inside":
                    interior = True
                elif state == "boundary":
                    span = math.hypot(float((hi - lo) * d[0]), float((hi - lo) * d[1]))
                    boundary_len += span
                    support_oids.add(oid)
                    contact_oids.add(oid)
        runs = supported_runs(line, holes)
        run_len = sum(math.hypot(float((hi - lo) * d[0]), float((hi - lo) * d[1]))
                      for lo, hi in runs)
        has_support = run_len > 1e-9
        tol = 1e-9
        if interior:
            tag = "interior"
        elif has_support and run_len >= length - tol:
            tag = "boundary-following"
        elif has_support:
            tag = "tangent-bonus-support"
        elif contact_oids:
            tag = "vertex-tangent"
        else:
            tag = "free"
        counts[tag] += 1
        row = {
            "id": line.line_id,
            "start": [str(x) for x in line.start],
            "end": [str(x) for x in line.end],
            "length": length,
            "boundary_len": boundary_len,
            "support_run_len": run_len,
            "support_runs": [[str(a), str(b)] for a, b in runs],
            "contact_oids": sorted(contact_oids),
            "tag": tag,
            "src": sorted({s.source for s in line.provenance}),
        }
        rows.append(row)
    (OUT / "stageA.json").write_text(json.dumps({"counts": dict(counts), "rows": rows}, indent=1))
    print("total", len(lines))
    for k, v in counts.most_common():
        print(f"  {k}: {v}")
    print("boundary-composited", counts["boundary-following"] + counts["tangent-bonus-support"])


if __name__ == "__main__":
    main()
