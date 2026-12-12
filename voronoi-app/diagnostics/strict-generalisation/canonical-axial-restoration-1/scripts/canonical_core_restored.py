"""Restored canonical problem assembly with explicit region-model identity.

Wraps the established building blocks (frozen bundle, exact pool, exact coverage,
doorway incidence, circulation) without modifying production code. Unlike the audited
`canonical_core.case_problem` (which silently used float `regions_wkb`), the canonical
constructors here only accept an explicitly identified exact proved_global region set.
"""
import json
from fractions import Fraction
from hashlib import sha256
from math import hypot

import networkx as nx
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.angular_optimisation import _obstacles
from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.exact_axial import (
    ExactCandidateSet, region_coverage, candidate_graph, _segment_graph,
)
from voronoi_app.exact_enumeration import exact_pool_from_dict
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.region_incidence_angular import halfplanes, positive_interior
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

from pathlib import Path

import experiments.kilo._common as C

REGION_MODEL_EXACT = "exact_proved_global"
REGION_MODEL_FLOAT = "float_anchor_approximate"


class CanonicalInputError(RuntimeError):
    """Raised when canonical inputs (exact proved_global cover) are unavailable."""


def _fp(obj):
    return sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def settlement_fingerprint(P):
    inputs = P.inputs
    cells = inputs["settlement"]["polygons_wkb"]
    return sha256(json.dumps(sorted(cells.items()), default=str).encode()).hexdigest()


def candidate_pool_fingerprint(P):
    # Canonical pool SHA (matches landscape/audit inventories 78eb65a158a7c72f...):
    # the exact pool serialised with the repository batch_store.encode convention
    # (json sort_keys, compact separators) over inputs["candidates"]["pool"].
    from voronoi_app.batch_store import encode
    return sha256(encode(P.inputs["candidates"]["pool"])).hexdigest()


def candidate_pool_raw_fingerprint(P):
    rows = [(l.line_id, str(l.start), str(l.end)) for l in P.lines]
    return sha256(json.dumps(rows).encode()).hexdigest()


def region_set_fingerprint(P):
    return _fp([(str(k), P.regions[k].wkb_hex) for k in sorted(P.regions)])


# ---------------------------------------------------------------------------
# Region loaders with explicit model identity
# ---------------------------------------------------------------------------
def load_exact_maximal_regions(path, statuses_key="maximal_regions", status_default="proved_global"):
    """Load an exact proved_global maximal-regions file; refuse anything unproved.

    Accepted layouts:
      * research/flat40/maximal-regions.json  -- {"regions": {key: {vertices, maximality}}}
        (proved_global when maximality.enlargement is null; a non-null enlargement is a
        witness of non-maximality and is rejected).
      * live crawler cover.json  -- {"regions": {key: {...}}, "status": {...}}
    Returns (regions, rings, meta). `rings` are exact Fraction rings for halfplanes().
    """
    data = json.load(open(path))
    regions = data["regions"]
    statuses = data.get("status", {}) if isinstance(data.get("status"), dict) else {}
    out, rings = {}, {}
    unresolved, nonmaximal = [], []
    for i, k in enumerate(regions):
        row = regions[k]
        status = statuses.get(k, status_default)
        if status != "proved_global":
            nonmaximal.append(k)
            continue
        if "maximality" in row:
            ml = row["maximality"]
            if not isinstance(ml, dict) or ml.get("enlargement") is not None:
                unresolved.append(k)
                continue
        verts = row["vertices"]
        ring = [tuple(Fraction(t) for t in v) for v in verts]
        if ring[0] != ring[-1]:
            ring = ring + [ring[0]]
        rings[i] = ring
        out[i] = Polygon([(float(x), float(y)) for x, y in ring[:-1]])
    if unresolved or nonmaximal:
        raise CanonicalInputError(
            f"region set not fully proved_global: unresolved={len(unresolved)} "
            f"nonmaximal={len(nonmaximal)}")
    return out, rings, {"region_count": len(out),
                        "declared_count": data.get("region_count", len(regions)),
                        "sha256": sha256(open(path, "rb").read()).hexdigest(),
                        "model": REGION_MODEL_EXACT}


def load_float_regions_wkb(regions_wkb):
    """Historical approximate-cover loader (retained for replay only, non-canonical).

    Accepts either WKB hex strings or the canonical `regions_exact` string-ring lists."""
    from shapely import from_wkb
    from shapely.geometry import Polygon
    out = {}
    for i, p in regions_wkb.items():
        if isinstance(p, str):
            out[int(i)] = from_wkb(p)
        else:
            out[int(i)] = Polygon([(float(Fraction(x)), float(Fraction(y))) for x, y in p])
    return out, {"model": REGION_MODEL_FLOAT}


# ---------------------------------------------------------------------------
# Problem assembly
# ---------------------------------------------------------------------------
class CanonicalProblem:
    def __init__(self, name, inputs, regions, region_meta, settlement_fp, rings=None):
        self.name = name
        self.inputs = inputs
        self.regions = regions
        self.region_meta = region_meta
        self.settlement_fp = settlement_fp
        self.rings = rings  # exact Fraction ring per region key (index-aligned)
        self.opened, self.occupied, self.accessible, self.B = _domain(inputs)
        self.polygons, _, _ = _settlement(inputs)
        frozen = exact_pool_from_dict(inputs["candidates"]["pool"])
        self.lines = frozen.candidates
        self.covers = region_coverage(self.lines, self.regions)
        self.covered_union = set().union(*self.covers) if self.covers else set()
        self.missing = set(self.regions) - self.covered_union
        self.clear = LineClearance(self.accessible, self.B, original_obstacles=self.occupied.values())
        idx = IndexedClearance(self.clear)
        self.doors, self.excluded_doors = extract_doors(inputs, idx, set(self.opened), self.polygons)
        self.cand_regions = [set(c) for c in self.covers]
        self.blocks = [b for b in inputs["topology"]["topology"]["occupied_blocks"] if b["kind"] != "boundary"]
        self.required = len(self.blocks)
        self.graph = candidate_graph(self.lines)
        self.cs = CycleSignatures(self.lines, self.graph, self.polygons, self.blocks)
        # doorway incidence -> candidate doors (positive interior)
        # NOTE: planes MUST come from the canonical exact ring (research register.py
        # build_checker). Rotating each edge direction by 90 deg (halfplanes()) or reading
        # the float Polygon exterior reverses/mirrors the inward normals, producing zero
        # incident regions for 15/100 doors; the original halfplanes(ring) is the only
        # convention under which every door has incidence (and matches config-aware F2).
        keys = list(self.regions)
        planes = {k: halfplanes(self.ring_for(k)) for k in keys}
        self.planes = planes
        tree = STRtree([self.regions[k] for k in keys])
        self.cand_doors = self._cand_doors(tree)

    def _cand_doors(self, tree):
        keys = list(self.regions)
        inc_per_door = []
        for d in self.doors:
            p = _exact_point((Fraction(d["point"][0]), Fraction(d["point"][1])))
            inc = [keys[int(j)] for j in tree.query(_outward_bounds(p, p))
                   if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in self.planes[keys[int(j)]])]
            inc_per_door.append(inc)
        cd = [set() for _ in self.lines]
        for c, line in enumerate(self.lines):
            for di, inc in enumerate(inc_per_door):
                if any(positive_interior(line.start, line.end, self.planes[k]) for k in inc):
                    cd[c].add(di)
        return cd

    def ring_for(self, k):
        if self.rings is None:
            raise CanonicalInputError(
                "exact ring geometry required for doorway incidence; none supplied")
        return self.rings[k]

    def rank(self, sel):
        return self.cs.rank(set(sel))

    def visible_doors(self, sel):
        s = set()
        for i in sel:
            s |= self.cand_doors[i]
        return s


def _require_exact(region_meta):
    if region_meta.get("model") != REGION_MODEL_EXACT:
        raise CanonicalInputError(
            f"canonical run requires {REGION_MODEL_EXACT} regions; got {region_meta.get('model')}")


def canonical_flat40_problem():
    inputs = C.load_inputs()
    settlement_fp = sha256(json.dumps(sorted(inputs["settlement"]["polygons_wkb"].items()),
                                      default=str).encode()).hexdigest()
    regions, rings, meta = load_exact_maximal_regions("research/flat40/maximal-regions.json")
    _require_exact(meta)
    return CanonicalProblem("flat40", inputs, regions, meta, settlement_fp, rings=rings)


def canonical_terrain_problem(name, exact_regions_path=None):
    """Canonical terrain problem. Requires an exact proved_global cover; never float."""
    if exact_regions_path is None:
        raise CanonicalInputError(
            f"no exact proved_global cover for {name}; refusing float regions_wkb fallback")
    from experiments.kilo.cross_morphology import load_case
    c, settlement, topology, candidates, analysis = load_case(name)
    inputs = {"settlement": settlement, "topology": topology, "candidates": candidates,
              "analysis": analysis}
    settlement_fp = sha256(json.dumps(sorted(settlement["polygons_wkb"].items()),
                                      default=str).encode()).hexdigest()
    regions, rings, meta = load_exact_maximal_regions(exact_regions_path)
    _require_exact(meta)
    return CanonicalProblem(name, inputs, regions, meta, settlement_fp, rings=rings)


# ---------------------------------------------------------------------------
# Selection helpers
# ---------------------------------------------------------------------------
def coverage_only_greedy(P):
    sel = set()
    covered = set()
    targets = set(P.regions)
    while covered != targets:
        avail = [i for i in range(len(P.lines)) if i not in sel]
        best = max(avail, key=lambda i: (len(P.cand_regions[i] - covered),
                                          float(P.lines[i].length), -i))
        sel.add(best)
        covered |= P.cand_regions[best]
    return sorted(sel)


def legacy_certify(P, selected):
    """Original canonical_core.certify contract (F1,F3,F4,F5; no F2) for comparison."""
    pool_lines = P.lines
    sel = sorted(selected)
    lines = [pool_lines[i] for i in sel]
    covered = set().union(*(P.cand_regions[i] for i in sel)) if sel else set()
    if covered != set(P.regions):
        return False, "F1 coverage"
    if nx.number_connected_components(_segment_graph(lines)) != 1:
        return False, "F3 connectivity"
    if not all(P.clear.permits_exact(l.start, l.end) for l in lines):
        return False, "F5 clearance"
    w = evaluate_circulation_lines(P.polygons, lines, P.blocks, P.clear)
    if w["independent_circulation_rank"] != P.required or w["lines_crossing_effective_occupied_space"]:
        return False, "F4 circulation"
    return True, "feasible"


DATA_ROOT = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"


def hill40_inputs():
    """Frozen Hill 40 settlement/topology/candidates from the cross-terrain snapshot
    (facewise records). NOT regenerated."""
    from pathlib import Path as _P
    xt = DATA_ROOT / "strict-generalisation/cross-terrain-constructive-1"
    face = DATA_ROOT / "strict-generalisation/facewise-1"
    refs = {k: v["record"] for k, v in json.loads((xt / "inputs.json").read_text())["hill-40"]["records"].items()}
    settlement = json.loads((face / "records" / refs["settlement"] / "output.json").read_text())
    topology = json.loads((face / "records" / refs["topology"] / "output.json").read_text())
    candidates = json.loads((face / "records" / refs["candidates"] / "output.json").read_text())
    return {"settlement": settlement, "topology": topology, "candidates": candidates}, refs


def canonical_hill40_problem(exact_regions_path):
    """Canonical Hill 40 problem from an exact proved_global cover + frozen inputs."""
    inputs, refs = hill40_inputs()
    settlement_fp = sha256(json.dumps(sorted(inputs["settlement"]["polygons_wkb"].items()),
                                      default=str).encode()).hexdigest()
    regions, rings, meta = load_exact_maximal_regions(exact_regions_path)
    _require_exact(meta)
    P = CanonicalProblem("hill40", inputs, regions, meta, settlement_fp, rings=rings)
    P.record_ids = refs
    return P
