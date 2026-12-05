"""Configuration-aware axial selectors (V1 rank-aware, V2 config-aware).

Uses the AUTHORITATIVE corrected Flat 40 problem: exact-rational 596 regions, 1534 frozen
candidates, exact door points + 596-positive-interior visibility (100/100), exact GF(2)
winding rank (CycleSignatures). Deterministic, no certified-map seeding.

Marginal contributions computed exactly:
  coverage   = newly covered regions (positive interior)
  doorway    = newly served doors
  component  = joins disconnected segment components / extends / isolates
  rank       = exact increase in independent circulation rank (GF(2))
  config     = downstream axial-graph connectivity gain (V2 only) / doorway-service redundancy
"""
import json
from fractions import Fraction
from math import hypot

import networkx as nx
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.angular_optimisation import _obstacles
from voronoi_app.exact_enumeration import exact_pool_from_dict
from voronoi_app.exact_axial import ExactCandidateSet, region_coverage, candidate_graph, _segment_graph
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.batch_methods import _domain, _settlement
import experiments.kilo._common as C

OUT = "diagnostics/strict-generalisation/axial-configuration-aware-selection-1"


class AuthProblem:
    def __init__(self):
        inputs = C.load_inputs()
        self.inputs = inputs
        self.opened, self.occupied, self.accessible, self.B = _domain(inputs)
        self.polygons, _, _ = _settlement(inputs)
        reg = json.load(open("research/flat40/maximal-regions.json"))["regions"]
        self.keys = list(reg)
        self.rings = {}
        polys = []
        for k in self.keys:
            pts = [tuple(Fraction(t) for t in v) for v in reg[k]["vertices"]]
            if pts[0] != pts[-1]:
                pts = pts + [pts[0]]
            self.rings[k] = pts
            polys.append(Polygon([(float(x), float(y)) for x, y in pts]))
        self.regions = {i: Polygon([(float(x), float(y)) for x, y in self.rings[k][:-1]]) for i, k in enumerate(self.keys)}
        self.key_to_idx = {k: i for i, k in enumerate(self.keys)}
        self.planes = {k: halfplanes(self.rings[k]) for k in self.keys}
        self.tree = STRtree(polys)
        frozen = exact_pool_from_dict(inputs["candidates"]["pool"])
        self.lines = frozen.candidates
        covers = region_coverage(self.lines, self.regions)
        # map covers region ids (0..595) already because regions dict is int-keyed
        self.covers = covers
        self.clear = LineClearance(self.accessible, self.B, original_obstacles=self.occupied.values())
        idx = IndexedClearance(self.clear)
        doors, _ = extract_doors(inputs, idx, set(self.opened), self.polygons)
        self.doors = doors
        self.inc_per_door = []
        for d in doors:
            p = _exact_point((Fraction(d["point"][0]), Fraction(d["point"][1])))
            inc = [self.keys[int(j)] for j in self.tree.query(_outward_bounds(p, p))
                   if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in self.planes[self.keys[int(j)]])]
            self.inc_per_door.append(inc)
        self.blocks = [b for b in inputs["topology"]["topology"]["occupied_blocks"] if b["kind"] != "boundary"]
        self.required = len(self.blocks)
        self.cs = CycleSignatures(self.lines, candidate_graph(self.lines), self.polygons, self.blocks)
        self.graph = candidate_graph(self.lines)
        self.cand_regions = [set(covers[i]) for i in range(len(self.lines))]
        self.cand_doors = self._cand_doors()

    def _cand_doors(self):
        cd = [set() for _ in self.lines]
        for c, line in enumerate(self.lines):
            for di, inc in enumerate(self.inc_per_door):
                if any(positive_interior(line.start, line.end, self.planes[k]) for k in inc):
                    cd[c].add(di)
        return cd

    def rank(self, sel):
        return self.cs.rank(set(sel))

    def visible_doors(self, sel):
        served = set()
        for i in sel:
            served |= self.cand_doors[i]
        return served
