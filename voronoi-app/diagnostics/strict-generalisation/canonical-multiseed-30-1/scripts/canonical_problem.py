"""Canonical F1-F5 problem for an arbitrary seed-40 terrain.

Reuses the EXACT same building blocks and conventions as the restored
`canonical_axial_restoration_1/scripts/canonical_core_restored.CanonicalProblem`
(frozen pool, exact positive-interior coverage, exact-ring doorway incidence via
halfplanes, CirculationSignatures, candidate_graph). The only difference is that the
region set is loaded from a generated proved_global cover for a named terrain rather than
a hard-coded Flat 40 / Hill 40 path. Approximate float regions are refused.
"""
import json
from fractions import Fraction
from hashlib import sha256

import networkx as nx
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.exact_axial import region_coverage, candidate_graph, _segment_graph
from voronoi_app.exact_enumeration import exact_pool_from_dict
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.region_incidence_angular import halfplanes, positive_interior
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

import terrain_inputs as TI

REGION_MODEL_EXACT = "exact_proved_global"
REGION_MODEL_FLOAT = "float_anchor_approximate"


class CanonicalInputError(RuntimeError):
    """Raised when canonical inputs (exact proved_global cover) are unavailable."""


def load_exact_maximal_regions(path, status_default="proved_global"):
    """Load an exact proved_global cover (canonical layout). Refuse anything unproved.

    Returns (regions dict idx->Polygon, rings dict idx->Fraction ring, meta)."""
    data = json.load(open(path))
    regions = data["regions"]
    statuses = data.get("status") if isinstance(data.get("status"), dict) else {}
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


def _require_exact(meta):
    if meta.get("model") != REGION_MODEL_EXACT:
        raise CanonicalInputError(
            f"canonical run requires {REGION_MODEL_EXACT}; got {meta.get('model')}")


class CanonicalProblem:
    def __init__(self, name, inputs, regions, region_meta, settlement_fp, rings=None):
        self.name = name
        self.inputs = inputs
        self.regions = regions
        self.region_meta = region_meta
        self.settlement_fp = settlement_fp
        self.rings = rings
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
            raise CanonicalInputError("exact ring geometry required for doorway incidence")
        return self.rings[k]

    def rank(self, sel):
        return self.cs.rank(set(sel))

    def visible_doors(self, sel):
        s = set()
        for i in sel:
            s |= self.cand_doors[i]
        return s


def canonical_terrain_problem(terrain, exact_regions_path, inputs):
    """Build the canonical problem for a frozen terrain using a proved_global cover."""
    if exact_regions_path is None:
        raise CanonicalInputError(
            f"no exact proved_global cover for {terrain}; refusing float regions_wkb fallback")
    regions, rings, meta = load_exact_maximal_regions(exact_regions_path)
    _require_exact(meta)
    settlement_fp = TI.settlement_fingerprint(inputs)
    P = CanonicalProblem(terrain, inputs, regions, meta, settlement_fp, rings=rings)
    return P
