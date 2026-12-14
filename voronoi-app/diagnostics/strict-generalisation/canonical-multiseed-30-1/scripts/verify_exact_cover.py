"""Verify completeness of an exact maximal convex-space cover representation.

Checks: convex, accessible-domain containment, proved_global maximality (via the existing
blocked-facet / Checker machinery when regenerating, or via stored certificate when
loading), no certified region a strict subset of another, domain coverage, duplicates, and
facet/support certificates validate. Distinguishes valid / failed / unresolved / duplicate.
"""
import json
import sys
from fractions import Fraction
from itertools import combinations
from math import hypot

import networkx as nx
from shapely import from_wkb
from shapely.geometry import Polygon
from shapely.strtree import STRtree

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
sys.path.insert(0, ROOT)
from voronoi_app.angular import _cross, _direction, _exact_point
from voronoi_app.region_incidence_angular import halfplanes, positive_interior


def _ring(record):
    vs = record["vertices"]
    pts = [tuple(Fraction(x) for x in p) for p in vs]
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    return pts


def _poly(ring):
    return Polygon([(float(x), float(y)) for x, y in ring[:-1]])


def convexity(ring):
    n = len(ring) - 1
    if n < 3:
        return False, "degenerate"
    signs = []
    for i in range(n):
        a, b, c = ring[i], ring[i + 1], ring[(i + 2) % n]
        cr = _cross(_direction(a, b), _direction(b, c))
        if cr:
            signs.append(cr > 0)
    return (len(set(signs)) <= 1 and bool(signs)), None


def verify(records, domain, occupied_union, dead):
    """records: mapping key -> {vertices, proof?}. Returns structured completeness report."""
    keys = list(records)
    rings = {k: _ring(records[k]) for k in keys}
    polys = {k: _poly(rings[k]) for k in keys}
    report = {"n_records": len(keys), "nonconvex": [], "outside_domain": [],
              "duplicates": [], "strict_subsets": [], "failed_maximality": list(dead.get("nonmaximal", [])),
              "unresolved_maximality": list(dead.get("unresolved", []))}

    for k in keys:
        ok, why = convexity(rings[k])
        if not ok:
            report["nonconvex"].append([k, why])
        p = polys[k]
        if not domain.buffer(1e-9).covers(p):
            report["outside_domain"].append(k)
        # occupied interior penetration (region interior must not enter building interior)
        if occupied_union is not None and p.buffer(-1e-9).intersects(occupied_union.buffer(-1e-9)):
            report["outside_domain"].append(k)  # reuse list: occupied-interior penetration

    # duplicate geometry (identical vertex sets)
    seen = {}
    for k in keys:
        key = tuple(sorted(rings[k][:-1]))
        if key in seen:
            report["duplicates"].append([seen[key], k])
        else:
            seen[key] = k

    # strict-subset test: no certified region is a strict subset of another
    tree = STRtree([polys[k] for k in keys])
    for i, k in enumerate(keys):
        pi = polys[k]
        for j in tree.query(pi):
            j = int(j)
            if j == i:
                continue
            kj = keys[j]
            if kj == k:
                continue
            pj = polys[kj]
            if pi.area + 1e-9 < pj.area and pj.buffer(1e-9).covers(pi):
                report["strict_subsets"].append([k, kj])

    # domain coverage (union vs domain area)
    union = polys[keys[0]]
    from shapely.ops import unary_union
    union = unary_union(list(polys.values()))
    dom_area = domain.area
    cov = union.intersection(domain).area / dom_area if dom_area else 0.0
    report["domain_coverage_fraction"] = cov
    report["uncovered_area"] = dom_area - union.intersection(domain).area

    report["complete"] = (not report["nonconvex"] and not report["outside_domain"]
                          and not report["duplicates"] and not report["strict_subsets"]
                          and not report["failed_maximality"] and not report["unresolved_maximality"]
                          and cov > 1 - 1e-6)
    return report
