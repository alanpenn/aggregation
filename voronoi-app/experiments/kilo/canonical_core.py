"""Canonical axial-map construction framework.

Reuses the certified frozen geometry/candidate archives and assembles the exact problem
with the corrected (596-region for Flat 40) maximal convex cover, then applies the
canonical deterministic selection (greedy_selection) and the established certification.

This is a NEW experiment module; it does not modify production code.
"""
import json
from fractions import Fraction
from math import hypot

import networkx as nx
from shapely import from_wkb
from shapely.geometry import Polygon

from voronoi_app.angular import LineClearance
from voronoi_app.angular_optimisation import _obstacles
from voronoi_app.exact_axial import (
    ExactCandidateSet, region_coverage, greedy_selection, candidate_graph, _segment_graph,
)
from voronoi_app.exact_enumeration import exact_pool_from_dict, exact_pool_to_dict
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.batch_methods import _settlement

import sys
sys.path.insert(0, ".")
from experiments.kilo import _common as C


def regions_from_json(path):
    reg = json.load(open(path))["regions"]
    out = {}
    for i, v in enumerate(reg.values()):
        out[i] = Polygon([(float(Fraction(x)), float(Fraction(y))) for x, y in v["vertices"]])
    return out


def canonical_problem_corrected_flat40():
    inputs = C.load_inputs()
    opened, occupied, accessible, union = C.domain(inputs)
    regions = regions_from_json("research/flat40/maximal-regions.json")
    frozen = exact_pool_from_dict(inputs["candidates"]["pool"])
    # rebuild ExactCandidateSet aligned to the 596-region cover
    covers = region_coverage(frozen.candidates, regions)
    covered = set().union(*covers) if covers else set()
    missing = set(regions) - covered
    ring = set(frozen.ring_candidates)
    pool = ExactCandidateSet(frozen.candidates, covers, ring, list(frozen.rejected),
                             set(frozen.fallback_regions) if hasattr(frozen, "fallback_regions") else set())
    clearance = LineClearance(accessible, union, original_obstacles=occupied.values())
    minx, miny, maxx, maxy = accessible.bounds
    tol = max(hypot(maxx - minx, maxy - miny) * 1e-9, 1e-12)
    obstacles, _ = _obstacles(accessible, union, tol)
    return {
        "inputs": inputs, "opened": opened, "occupied": occupied, "accessible": accessible,
        "union": union, "regions": regions, "pool": pool, "clearance": clearance,
        "obstacles": obstacles, "missing_regions": missing,
    }


def obstacle_tuples(problem):
    from fractions import Fraction as F
    return [(F(q.x).limit_denominator(10**9), F(q.y).limit_denominator(10**9)) for q in problem["obstacles"]]


def certify(problem, selected):
    """Independent full certification F1-F5 using the established validators."""
    import networkx as nx
    pool = problem["pool"]
    sel = sorted(selected)
    lines = [pool.candidates[i] for i in sel]
    covered = set().union(*(pool.covers[i] for i in sel)) if sel else set()
    if covered != set(problem["regions"]):
        return False, "F1 coverage"
    if nx.number_connected_components(_segment_graph(lines)) != 1:
        return False, "F3 connectivity"
    if not all(problem["clearance"].permits_exact(l.start, l.end) for l in lines):
        return False, "F5 clearance"
    polygons, _, _ = _settlement(problem["inputs"])
    blocks = problem["inputs"]["topology"]["topology"]["occupied_blocks"]
    w = evaluate_circulation_lines(polygons, lines, blocks, problem["clearance"])
    required = len([b for b in blocks if b["kind"] != "boundary"])
    if w["independent_circulation_rank"] != required or w["lines_crossing_effective_occupied_space"]:
        return False, "F4 circulation"
    return True, "feasible"




def case_problem(name):
    """Build canonical problem for an extended-terrain case using its certified cover."""
    from experiments.kilo.cross_morphology import load_case, domain_of
    from voronoi_app.angular import LineClearance as _LC
    from shapely import from_wkb
    from voronoi_app.angular_optimisation import _obstacles as _obs
    c, settlement, topology, candidates, analysis = load_case(name)
    polygons, opened, occupied, accessible, occ_union = domain_of(settlement, topology)
    regions = {int(i): from_wkb(p) for i, p in candidates["regions_wkb"].items()}
    frozen = exact_pool_from_dict(candidates["pool"])
    covers = region_coverage(frozen.candidates, regions)
    pool = ExactCandidateSet(frozen.candidates, covers, set(frozen.ring_candidates),
                             list(frozen.rejected),
                             set(frozen.fallback_regions) if hasattr(frozen, "fallback_regions") else set())
    clearance = _LC(accessible, occ_union, original_obstacles=occupied.values())
    obstacles, _ = _obs(accessible, occ_union, 1e-9)
    return {"inputs": {"settlement": settlement, "topology": topology, "candidates": candidates},
            "opened": opened, "occupied": occupied, "accessible": accessible, "union": occ_union,
            "regions": regions, "pool": pool, "clearance": clearance, "obstacles": obstacles,
            "polys_cells": polygons}
