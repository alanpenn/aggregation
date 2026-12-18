"""Exact selected-line intersection computation and rendering-extent verification.

Uses the codebase's exact segment-intersection routine (voronoi_app.angular._intersections)
on the exact Fraction endpoints of the final selected segments. Read-only: does not extend
lines, add graph edges, or modify candidate coordinates.
"""
import math
import sys
from fractions import Fraction
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
for p in (ROOT, str(Path(ROOT) / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

from voronoi_app.angular import _intersections


def _frac_pair(pt):
    return (pt[0] if isinstance(pt[0], Fraction) else Fraction(pt[0]),
            pt[1] if isinstance(pt[1], Fraction) else Fraction(pt[1]))


def selected_intersections(exact_lines):
    """Return list of pairwise intersection records between selected segments.

    Each record: the two candidate ids, the intersection point (float), and whether it is a
    proper crossing (strictly interior to both segments) or an endpoint/shared-point contact.
    """
    segs = [(L["candidate_id"], _frac_pair(L["start"]), _frac_pair(L["end"])) for L in exact_lines]
    recs = []
    for i in range(len(segs)):
        cid_i, a, b = segs[i]
        for j in range(i + 1, len(segs)):
            cid_j, c, d = segs[j]
            pts = _intersections(a, b, c, d)
            if not pts:
                continue
            for p in pts:
                # classify: proper if strictly interior to both segments
                def strictly_interior(p, s, e):
                    if p == s or p == e:
                        return False
                    # collinear check is guaranteed by _intersections; interior iff within open bbox
                    return (min(s[0], e[0]) <= p[0] <= max(s[0], e[0])
                            and min(s[1], e[1]) <= p[1] <= max(s[1], e[1]))
                proper = strictly_interior(p, a, b) and strictly_interior(p, c, d)
                recs.append({
                    "pairs": [cid_i, cid_j],
                    "point": (float(p[0]), float(p[1])),
                    "proper": bool(proper),
                    "endpoint": (not proper),
                })
    return recs


def clearance_to_extent(extent, point):
    """Minimum distance from point to the four sides of the plot extent (data units)."""
    x0, y0, x1, y1 = extent
    px, py = point
    return min(px - x0, x1 - px, py - y0, y1 - py)


def inside_extent(extent, point, eps=0.0):
    x0, y0, x1, y1 = extent
    return (x0 - eps) <= point[0] <= (x1 + eps) and (y0 - eps) <= point[1] <= (y1 + eps)


def segment_inside_extent(extent, start, end, eps=0.0):
    return inside_extent(extent, (float(start[0]), float(start[1])), eps) and \
           inside_extent(extent, (float(end[0]), float(end[1])), eps)
