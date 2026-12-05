"""Exact line-versus-occupied-geometry contact classification (fractions only)."""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache

from voronoi_app.angular import _cross, _direction, _exact_point


def segment_polygon_relations(start, end, polygon):
    """Return exact contact structure of a segment against one polygon.

    Intersection key points parameterise the segment t in [0, 1]. Between
    consecutive keys the segment is either strictly inside, strictly outside,
    or running along the polygon boundary.
    """
    d = _direction(start, end)
    dd = d[0] * d[0] + d[1] * d[1]
    keys = {Fraction(0), Fraction(1)}
    edges = []
    for ring_index, ring in enumerate((polygon.exterior, *polygon.interiors)):
        pts = [_exact_point(p) for p in ring.coords]
        edges.extend((tuple(p), tuple(q), ring_index) for p, q in zip(pts, pts[1:]))
    collinear_edges = []
    for p, q, ring_index in edges:
        e = _direction(p, q)
        ap = _direction(start, p)
        den = _cross(d, e)
        if den:
            t = _cross(ap, e) / den
            u = _cross(ap, d) / den
            if 0 < t < 1 and 0 <= u <= 1:
                keys.add(t)
        elif _cross(ap, d) == 0:
            for pt in (p, q):
                t = (pt[0] - start[0]) / d[0] if d[0] else (pt[1] - start[1]) / d[1]
                if 0 < t < 1:
                    keys.add(t)
            ts = [pt[0] if d[0] else pt[1] for pt in (p, q)]
            lo, hi = min(ts), max(ts)
            axis = 0 if d[0] else 1
            # overlap parameter range of the collinear edge sub-segment
            ta = (lo - start[axis]) / d[axis]
            tb = (hi - start[axis]) / d[axis]
            lo_t, hi_t = max(Fraction(0), min(ta, tb)), min(Fraction(1), max(ta, tb))
            if lo_t < hi_t:
                collinear_edges.append((lo_t, hi_t))
    ordered = sorted(keys)
    intervals = []
    for low, high in zip(ordered, ordered[1:]):
        if low == high:
            continue
        mid = (low + high) / 2
        point = (start[0] + mid * d[0], start[1] + mid * d[1])
        on_boundary = any(lo <= mid <= hi for lo, hi in collinear_edges)
        location = _ring_locations(polygon, point)
        if on_boundary:
            state = "boundary"
        elif location == "inside":
            state = "inside"
        else:
            state = "outside"
        intervals.append((low, high, state))
    return ordered, intervals


def _ring_locations(polygon, point):
    inside = False
    for ring in (polygon.exterior, *polygon.interiors):
        pts = [_exact_point(p) for p in ring.coords]
        hit = False
        for a, b in zip(pts, pts[1:]):
            if (a[1] > point[1]) != (b[1] > point[1]):
                x = a[0] + (point[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                if x > point[0]:
                    hit = not hit
        inside = hit if ring is polygon.exterior else (inside and not hit)
    return "inside" if inside else "outside"


def classify(start, end, occupied_polygons):
    """Aggregate all polygon contacts for one axial interval.

    Returns contact keys (exact points), the set of touching obstacle ids,
    an "interior" list of intervals lying in occupied interior, and the set of
    occupied components/vertices involved.
    """
    d = _direction(start, end)
    length2 = d[0] * d[0] + d[1] * d[1]

    def at(t):
        return (start[0] + t * d[0], start[1] + t * d[1])

    interior_segments = []
    boundary_segments = []
    contacts = defaultdict(set)  # key -> set of obstacle ids
    for oid, polygon in occupied_polygons.items():
        keys, intervals = segment_polygon_relations(start, end, polygon)
        for low, high, state in intervals:
            if state == "inside":
                interior_segments.append((low, high, oid))
            elif state == "boundary":
                boundary_segments.append((low, high, oid))
        for t in keys:
            if 0 <= t <= 1:
                contacts[at(t)].add(oid)
    return {
        "contacts": {k: v for k, v in contacts.items()},
        "interior": interior_segments,
        "boundary": boundary_segments,
        "point": at,
        "length2": length2,
    }


def vertex_index(occupied_polygons):
    """Map exact occupied vertex -> list of (obstacle id, ring index, vertex index)."""
    index = defaultdict(list)
    for oid, polygon in occupied_polygons.items():
        for ring_index, ring in enumerate((polygon.exterior, *polygon.interiors)):
            pts = [_exact_point(p) for p in ring.coords[:-1]]
            for vi, p in enumerate(pts):
                index[p].append((oid, ring_index, vi))
    return index
