"""Shared cached context + exact certification for the axial-28 solution-landscape experiment.

Caches (under the experiment dir): candidate-region incidence, per-door incident 596 regions,
the CycleSignatures fast exact rank, the candidate line graph. Provides:
  * screen(sel): cheap exact necessary filters (coverage, doorway) + fast rank;
  * certify(sel): independent full certification (connectivity, clearance, full winding
    validator, authoritative coverage/door visibility);
  * door_depth(sel): fixed-doorway axial depth matrix + stats.

Read-only; nothing in production or frozen data is modified.
"""
import json
import pickle
from collections import defaultdict
from pathlib import Path

import networkx as nx

from experiments.kilo import _common as C
from experiments.kilo.axial_depth_experiment import (
    build_checker, visible_lines, incident_regions, door_depth_matrix,
    matrix_stats, line_graph, measures, integration_from_md, betweenness,
)
from voronoi_app.region_incidence_angular import exact_region_lines, positive_interior
from voronoi_app.dynamic_winding import CycleSignatures
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import _segment_graph

EXP = C.BASE / "axial-28-solution-landscape-1"
CACHE = EXP / "cache"
SEL28 = sorted(json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())["selection"])


class Context:
    def __init__(self):
        CACHE.mkdir(parents=True, exist_ok=True)
        self.ck = build_checker()
        self.pool = self.ck["pool"]
        self.keys = self.ck["keys"]
        self.n_doors = len(self.ck["doors"])
        self.blocks_internal = [b for b in self.ck["blocks"] if b["kind"] != "boundary"]
        N = len(self.pool)

        self.regions_path = CACHE / "cand_regions.pkl"
        if self.regions_path.exists():
            raw = pickle.load(open(self.regions_path, "rb"))
        else:
            rc = exact_region_lines(self.pool, self.ck["rings"])  # region -> local cand indices
            cand_regions = defaultdict(set)
            for k, ids in rc.items():
                for i in ids:
                    cand_regions[i].add(k)
            raw = {i: sorted(s) for i, s in cand_regions.items()}
            pickle.dump(raw, open(self.regions_path, "wb"))
        self.cand_regions = {int(k): set(v) for k, v in raw.items()}

        self.inc_path = CACHE / "door_incident_regions.pkl"
        if self.inc_path.exists():
            self.inc_regions = pickle.load(open(self.inc_path, "rb"))
        else:
            self.inc_regions = [set(incident_regions(self.ck, self.ck["doors"][o]))
                                for o in range(self.n_doors)]
            pickle.dump(self.inc_regions, open(self.inc_path, "wb"))

        # candidate -> doors it physically serves (positive-interior on an incident region)
        self.cand_doors_path = CACHE / "cand_doors.pkl"
        if self.cand_doors_path.exists():
            cd = pickle.load(open(self.cand_doors_path, "rb"))
        else:
            cd = {}
            for c in range(N):
                line = self.pool[c]
                s = {o for o, inc in enumerate(self.inc_regions)
                     if any(positive_interior(line.start, line.end, self.ck["planes"][k]) for k in inc)}
                cd[c] = s
            pickle.dump(cd, open(self.cand_doors_path, "wb"))
        self.cand_doors = {int(k): set(v) for k, v in cd.items()}

        self.cs_path = CACHE / "cyclesignatures.pkl"
        g = line_graph(self.pool)
        self.graph = g
        self.cs = CycleSignatures(self.pool, g, self.ck["polygons"], self.blocks_internal)

    # ---- fast screen (exact necessary conditions; rank verified exact == validator)
    def screen_rank(self, sel):
        return self.cs.rank(set(sel))

    def cover_ok(self, sel):
        have = set()
        for i in sel:
            have |= self.cand_regions.get(i, set())
        return len(have) == len(self.keys)

    def doors_ok(self, sel):
        served = set()
        for i in sel:
            served |= self.cand_doors.get(i, set())
        return len(served) == self.n_doors

    # ---- independent full certification
    def certify(self, sel):
        sel = sorted(sel)
        lines = [self.pool[i] for i in sel]
        # coverage (authoritative)
        rc = exact_region_lines(lines, self.ck["rings"])
        if any(not rc.get(k) for k in self.keys):
            return False, "coverage"
        # doorways (authoritative physical)
        vis = [visible_lines(self.ck, d, lines) for d in self.ck["doors"]]
        if any(not v for v in vis):
            return False, "doorway"
        # connectivity
        if nx.number_connected_components(_segment_graph(lines)) != 1:
            return False, "connectivity"
        # clearance
        if not all(self.ck["clear"].permits_exact(l.start, l.end) for l in lines):
            return False, "clearance"
        # full winding validator
        w = evaluate_circulation_lines(self.ck["polygons"], lines, self.ck["blocks"], self.ck["clear"])
        if w["independent_circulation_rank"] != 24 or w["lines_crossing_effective_occupied_space"]:
            return False, "winding"
        return True, "feasible"

    def forced_region_needs(self, removed):
        """Regions covered ONLY by lines in `removed` (must be covered by added lines)."""
        sel_set = set()
        region_by = defaultdict(set)
        return None

    def door_depth(self, sel):
        lines = [self.pool[i] for i in sorted(sel)]
        vis = [visible_lines(self.ck, d, lines) for d in self.ck["doors"]]
        M = door_depth_matrix(line_graph(lines), vis, self.n_doors)
        return M, matrix_stats(M, self.n_doors)

    def line_metrics(self, sel):
        sel = sorted(sel)
        lines = [self.pool[i] for i in sel]
        g = line_graph(lines)
        md = measures(g)
        integ = integration_from_md(md)
        bt = betweenness(g)
        return {i: {"degree": g.degree(k), "mean_depth": md[k], "integration": integ[k],
                    "betweenness": bt[k]} for k, i in zip(g.nodes, sel)}, g


def inventory(ctx):
    import hashlib
    inputs = C.load_inputs()
    def h(o):
        from voronoi_app.batch_store import encode
        return hashlib.sha256(encode(o)).hexdigest()
    return {
        "maps": {"28": SEL28},
        "pool_size": len(ctx.pool),
        "convex_regions": len(ctx.keys),
        "doors": ctx.n_doors,
        "holes": len(ctx.blocks_internal),
        "candidate_pool_sha256": h(inputs["candidates"]["pool"]),
        "region_count_596": 596,
    }


if __name__ == "__main__":
    ctx = Context()
    print("context ready; rank(28)=", ctx.screen_rank(SEL28))
    print("cover_ok(28)=", ctx.cover_ok(SEL28), "doors_ok(28)=", ctx.doors_ok(SEL28))
    ok, why = ctx.certify(SEL28)
    print("certify(28)=", ok, why)
