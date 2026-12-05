"""Cross-morphology standardised exchange experiment.

Per settlement: load certified pool + a reference reduced map; run one-for-one and bounded
two-for-two same-cardinality exchanges with an exact filter cascade (necessary conditions)
then FULL independence certification (clearance, convex coverage, authoritative doorway
visibility, connected segment network, circulation rank == required). Records everything
needed for invariance analysis and certificate validation.

Reuses exact geometry via cross_morphology.load_case / domain_of.
"""
import json
import os
from collections import Counter, defaultdict
from fractions import Fraction

import networkx as nx
import numpy as np
from shapely import from_wkb
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.exact_axial import candidate_graph, _segment_graph
from voronoi_app.exact_enumeration import exact_pool_from_dict
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines

from experiments.kilo.cross_morphology import D, load_case, domain_of
from experiments.kilo.invariance_common import (mean_depths, inverse_md, conventional_integration,
                                                 choice, depth_matrix_from_sets)

OUT = "diagnostics/strict-generalisation/axial-cross-morphology-exchanges-1"


class CaseCtx:
    def __init__(self, name):
        c, settlement, topology, candidates, analysis = load_case(name)
        self.name = name
        self.config = c.get("configuration", {})
        self.terrain = self.config.get("terrain_provider")
        self.seed = c.get("seed")
        polygons, opened, occupied, accessible, occ_union = domain_of(settlement, topology)
        self.polygons = polygons
        self.opened = opened
        self.occupied = occupied
        self.accessible = accessible
        self.occ_union = occ_union
        self.tk = topology["topology"]
        self.blocks = self.tk["occupied_blocks"]
        self.required_rank = self.tk["required_circulation_rank"]
        self.holes = len(self.tk["internal_blocks"])
        pool = exact_pool_from_dict(candidates["pool"])
        self.pool = pool.candidates
        self.candidates_summary = candidates.get("pool_summary")
        regions = {int(i): from_wkb(p) for i, p in candidates["regions_wkb"].items()}
        self.regions = regions
        self.keys = list(regions)
        self.planes = {}
        for k, poly in regions.items():
            pts = [(Fraction(x), Fraction(y)) for x, y in poly.exterior.coords]
            if pts[0] != pts[-1]:
                pts = pts + [pts[0]]
            self.planes[k] = halfplanes(pts)
        self.tree = STRtree([regions[k] for k in self.keys])
        self.clear = LineClearance(accessible, occ_union, original_obstacles=occupied.values())
        idx = IndexedClearance(self.clear)
        doors, _ = extract_doors({"settlement": settlement}, idx, set(opened), polygons)
        self.doorpts = [(_exact_point((Fraction(d["point"][0]), Fraction(d["point"][1]))), d) for d in doors]
        self.analysis = analysis
        self.reference = None  # set by caller

    def inc_regions(self, p):
        cand = [int(j) for j in self.tree.query(_outward_bounds(p, p))]
        return [self.keys[j] for j in cand
                if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in self.planes[self.keys[j]])]

    def visible(self, lines):
        out = []
        for p, d in self.doorpts:
            inc = self.inc_regions(p)
            s = [li for li, line in enumerate(lines)
                 if any(positive_interior(line.start, line.end, self.planes[k]) for k in inc)]
            out.append(s)
        return out

    def region_cover(self, lines):
        # positive-interior region coverage per selected line (local index)
        cov = [set() for _ in lines]
        for k in self.keys:
            for li, line in enumerate(lines):
                if positive_interior(line.start, line.end, self.planes[k]):
                    cov[li].add(k)
        return cov

    def certify(self, sel_ids):
        """Full independent certification. Returns (ok, reason)."""
        sel = sorted(sel_ids)
        lines = [self.pool[i] for i in sel]
        # coverage
        cov = self.region_cover(lines)
        have = set().union(*cov) if cov else set()
        if len(have) != len(self.keys):
            return False, "coverage"
        # doorway visibility
        vis = self.visible(lines)
        if any(not v for v in vis):
            return False, "doorway"
        # connectivity (segment network)
        if nx.number_connected_components(_segment_graph(lines)) != 1:
            return False, "connectivity"
        # clearance
        if not all(self.clear.permits_exact(l.start, l.end) for l in lines):
            return False, "clearance"
        # circulation
        w = evaluate_circulation_lines(self.polygons, lines, self.blocks, self.clear)
        if w["independent_circulation_rank"] != self.required_rank or w["lines_crossing_effective_occupied_space"]:
            return False, "winding"
        return True, "feasible"

    def measures(self, sel_ids):
        sel = sorted(sel_ids)
        lines = [self.pool[i] for i in sel]
        g = candidate_graph(lines)
        md = mean_depths(g)
        ra, rra, integ = conventional_integration(md)
        btw_n, btw_raw = choice(g)
        vis = self.visible(lines)
        M = depth_matrix_from_sets(g, vis, len(vis))
        return {"ids": sel, "n": g.number_of_nodes(), "edges": g.number_of_edges(),
                "global_md": float(np.mean(list(md.values()))),
                "mean_integration_RRA": float(np.mean(list(integ.values()))),
                "inverse_mean_depth": float(np.mean([inverse_md(md)[k] for k in md])),
                "mean_choice": float(np.mean(list(btw_n.values()))),
                "max_choice": float(np.max(list(btw_n.values()))),
                "total_length": float(sum(float(l.length) for l in lines)),
                "doorway_M": M, "visible": vis}

    # ---- cached helpers for fast exchange filtering
    def build_caches(self):
        from voronoi_app.region_incidence_angular import positive_interior
        self.cand_regions = [set() for _ in self.pool]
        for c, line in enumerate(self.pool):
            for k in self.keys:
                if positive_interior(line.start, line.end, self.planes[k]):
                    self.cand_regions[c].add(k)
        self.inc_cache = [self.inc_regions(p) for p, _ in self.doorpts]
        self.cand_doors = [set() for _ in self.pool]
        for c, line in enumerate(self.pool):
            for di, inc in enumerate(self.inc_cache):
                if any(positive_interior(line.start, line.end, self.planes[k]) for k in inc):
                    self.cand_doors[c].add(di)

    def certify_fast(self, sel_ids):
        """Certification reusing cached region/door sets; still runs the exact winding validator."""
        sel = sorted(sel_ids)
        lines = [self.pool[i] for i in sel]
        have = set()
        for i in sel:
            have |= self.cand_regions[i]
        if len(have) != len(self.keys):
            return False, "coverage"
        served = set()
        for i in sel:
            served |= self.cand_doors[i]
        if len(served) != len(self.doorpts):
            return False, "doorway"
        if nx.number_connected_components(_segment_graph(lines)) != 1:
            return False, "connectivity"
        if not all(self.clear.permits_exact(l.start, l.end) for l in lines):
            return False, "clearance"
        w = evaluate_circulation_lines(self.polygons, lines, self.blocks, self.clear)
        if w["independent_circulation_rank"] != self.required_rank or w["lines_crossing_effective_occupied_space"]:
            return False, "winding"
        return True, "feasible"
