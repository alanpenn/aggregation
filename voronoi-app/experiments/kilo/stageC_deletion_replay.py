"""Stage C — single-line deletion replay under the authoritative 596-region doorway predicate.

Read-only. For the archived 29-H, 29-S and the 28-line map, test removing each single
selected candidate and check independently:
  * convex coverage (596): does some line cover each region of the 596 cover?
  * doorway access (596, exact positive-interior): does some line give access to each door?
  * connectivity of the noded segment network;
  * circulation rank 24/24 (exact production validator);
  * clearance.
Report, per removal, the precise failing requirements. Never modifies the maps.
"""
import json
from fractions import Fraction

import networkx as nx
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior, exact_region_lines
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines
from voronoi_app.exact_axial import _segment_graph
from experiments.kilo import _common as C

OUT = C.BASE / "convex-nerve-1" / "stageC"
SEL28 = json.loads((OUT / "certificate-28.json").read_text())["selection"]


class Checker:
    def __init__(self):
        inputs = C.load_inputs()
        self.inputs = inputs
        self.opened, self.occupied, self.accessible, self.B = _domain(inputs)
        self.polygons, _, _ = _settlement(inputs)
        self.clear = LineClearance(self.accessible, self.B, original_obstacles=self.occupied.values())
        idx = IndexedClearance(self.clear)
        self.pool = C.load_lines().candidates
        reg = json.load(open(C.Path("research/flat40/maximal-regions.json")))["regions"]
        keys = list(reg)
        rings = {}
        polys = []
        for k in keys:
            pts = [tuple(Fraction(t) for t in v) for v in reg[k]["vertices"]]
            if pts[0] != pts[-1]:
                pts = pts + [pts[0]]
            rings[k] = pts
            polys.append(Polygon([(float(p[0]), float(p[1])) for p in pts]))
        self.keys = keys
        self.planes = {k: halfplanes(rings[k]) for k in keys}
        self.tree = STRtree(polys)
        self.reg_cover = exact_region_lines(self.pool, rings)  # region -> set(lines)
        self.rings = rings
        doors, _ = extract_doors(inputs, idx, set(self.opened), self.polygons)
        # per door: incident 596 regions
        self.door_regions = []
        for d in doors:
            p = _exact_point((Fraction(d["point"][0]), Fraction(d["point"][1])))
            cand = [int(j) for j in self.tree.query(_outward_bounds(p, p))]
            self.door_regions.append([self.keys[j] for j in cand
                                      if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in self.planes[self.keys[j]])])
        self.blocks = inputs["topology"]["topology"]["occupied_blocks"]
        self.settlement = self.polygons

    def cover(self, sel):
        lines = [self.pool[i] for i in sorted(sel)]
        rc = exact_region_lines(lines, self.rings)  # region_key -> set(local line indices)
        uncovered = [k for k in self.keys if not rc.get(k)]
        return uncovered

    def doors(self, sel):
        lines = {i: self.pool[i] for i in sel}
        missing = []
        for di, inc in enumerate(self.door_regions):
            if not any(positive_interior(lines[i].start, lines[i].end, self.planes[k])
                       for i in sel for k in inc):
                missing.append(di)
        return missing

    def connected(self, sel):
        g = _segment_graph([self.pool[i] for i in sorted(sel)])
        return nx.number_connected_components(g)

    def winding(self, sel):
        return evaluate_circulation_lines(self.settlement, [self.pool[i] for i in sorted(sel)],
                                          self.blocks, self.clear)

    def clearance(self, sel):
        return all(self.clear.permits_exact(self.pool[i].start, self.pool[i].end) for i in sel)

    def assess(self, sel):
        miss_reg = self.cover(sel)
        miss_door = self.doors(sel)
        comps = self.connected(sel)
        w = self.winding(sel)
        clear = self.clearance(sel)
        fail = []
        if miss_reg:
            fail.append("convex")
        if miss_door:
            fail.append("doorway")
        if comps != 1:
            fail.append("connectivity")
        if w["independent_circulation_rank"] != 24:
            fail.append("winding")
        if not clear:
            fail.append("clearance")
        return {"failures": fail, "missing_regions": len(miss_reg), "missing_doors": miss_door,
                "components": comps, "rank": w["independent_circulation_rank"]}


def main():
    ck = Checker()
    H, _ = C.selected("29-H"); Hm = set(H)
    S, _ = C.selected("29-S"); Sm = set(S)
    maps = {"29-H": sorted(Hm), "29-S": sorted(Sm), "28": sorted(SEL28)}
    report = {"maps": {}}
    for name, sel in maps.items():
        base = ck.assess(set(sel))
        row = {"size": len(sel), "assess_self": {"failures": base["failures"],
               "rank": base["rank"], "components": base["components"],
               "missing_regions": base["missing_regions"], "missing_doors": base["missing_doors"]},
               "removals": []}
        for l in sorted(sel):
            a = ck.assess(set(sel) - {l})
            row["removals"].append({"removed": l, "failures": a["failures"],
                                    "missing_regions": a["missing_regions"],
                                    "missing_doors": a["missing_doors"],
                                    "components": a["components"], "rank": a["rank"],
                                    "valid": not a["failures"]})
        row["valid_deletions"] = [r["removed"] for r in row["removals"] if r["valid"]]
        report["maps"][name] = row
        print(name, "size", len(sel), "self-failures", base["failures"],
              "| valid deletions:", row["valid_deletions"])
    (OUT / "deletion-replay.json").write_text(json.dumps(report, indent=1))
    print("written deletion-replay.json")


if __name__ == "__main__":
    main()
