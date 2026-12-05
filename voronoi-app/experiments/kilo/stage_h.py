"""Stage H: blocked extent beyond each 1,534 candidate endpoint."""
import json
from collections import Counter
from fractions import Fraction

import math

from voronoi_app.angular import _cross, _direction

from experiments.kilo import _common as C
from experiments.kilo.stage_d import prepare_parts
from voronoi_app.angular import _ring_location

OUT = C.BASE / "open-space-tangent-audit-1"
STEPS = 200          # samples per unit
LIMIT = Fraction(1)  # search up to 1 unit beyond each endpoint


def blocked_extent(point, sign, scale, prepared):
    """Length (units) along the continuation direction that stays strictly inside a block."""
    for rings, bounds in prepared:
        # skip parts whose bounds cannot reach the probe line within LIMIT
        pass
    t = Fraction(0)
    dt = Fraction(1, STEPS)
    # sample; return first distance where space is open (or LIMIT)
    while t <= LIMIT:
        p = tuple(point[i] + sign * t * scale[i] for i in range(2))
        if not inside_any(p, prepared):
            return float(t)
        t += dt
    return float(LIMIT)


def inside_any(p, prepared):
    from voronoi_app.angular import _inside_prepared
    return any(_inside_prepared(p, rings) for rings, _ in prepared)


def prepare_with_bounds(union):
    from shapely.geometry import Polygon
    from voronoi_app.angular import _prepare_polygon
    from voronoi_app.axial_generator import _parts
    out = []
    for part in _parts(union):
        if not isinstance(part, Polygon):
            continue
        rings = _prepare_polygon(Polygon(part))
        out.append((rings, rings[0][1]))
    return out


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    lines = C.load_lines().candidates
    prepared = prepare_with_bounds(union)
    base = {r["id"]: r for r in json.loads((OUT / "stageF.json").read_text())["rows"]}
    rows = []
    counts = Counter()
    for line in lines:
        d = _direction(line.start, line.end)
        peak = max(abs(d[0]), abs(d[1]))
        scale = (d[0] / peak, d[1] / peak)
        a = blocked_extent(line.start, -1, scale, prepared)
        b = blocked_extent(line.end, 1, scale, prepared)
        longest = max(a, b)
        cls = base[line.line_id]["class"]
        cat = "attached" if longest <= 0.02 else ("folded" if longest >= 0.05 else "grazing")
        row = {"id": line.line_id, "class": cls, "beyond_start": a, "beyond_end": b,
               "folded": cat == "folded", "category": cat,
               "start": [str(x) for x in line.start], "end": [str(x) for x in line.end],
               "length": line.length, "sources": sorted({s.source for s in line.provenance})}
        rows.append(row)
        counts[(cls, cat)] += 1
    (OUT / "stageH.json").write_text(json.dumps({"counts": {str(k): v for k, v in counts.items()},
                                                 "rows": rows}, indent=1))
    for k, v in sorted(counts.items()):
        print(k, v)
    folded = sum(1 for r in rows if r["folded"])
    print("folded", folded, "clean", len(rows) - folded)


if __name__ == "__main__":
    main()
