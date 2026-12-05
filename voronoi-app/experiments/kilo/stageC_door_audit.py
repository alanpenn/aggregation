"""Stage C audit — 292-region doorway incidence vs authoritative 596-region access.

Read-only. For every doorway:
  * 292-region group  = union of its archival-292 incident regions' candidates
                        (= study.doors, used by the minimum programme);
  * 596-region group  = union of its incident 596-cover regions' candidates, computed
                        with the exact positive-interior predicate (= authoritative);
and per candidate reports which doors' 292 and 596 memberships agree.

Writes doorway-audit.json under the Stage C directory.
"""
import json
from fractions import Fraction

from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior, exact_region_lines
from voronoi_app.research_data import data_root
from experiments.near_collinear_consolidation import verified_study
from experiments.kilo import _common as C

OUT = C.BASE / "convex-nerve-1" / "stageC"
SEL = C.BASE / "flat40-maximal-convex-axial-selection-1"


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, B = _domain(inputs)
    polygons, _, _ = _settlement(inputs)
    clear = LineClearance(accessible, B, original_obstacles=occupied.values())
    idx = IndexedClearance(clear)
    pool = C.load_lines().candidates
    N = len(pool)

    # authoritative 596 cover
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
    planes = {k: halfplanes(rings[k]) for k in keys}
    tree = STRtree(polys)
    # 596-region -> covering lines (positive interior)
    reg_cover = exact_region_lines(pool, rings)

    # 292 archival door groups (authoritative comparison target from the minimum programme)
    study, _, _, _ = verified_study(data_root() / "migration-sha256-2026-11-24.json")
    base_doors_292 = [set(g) for g in study.doors]

    # door points
    doors, excluded = extract_doors(inputs, idx, set(opened), polygons)
    assert len(doors) == 100

    per_door = []
    fn_pairs = []   # (door, candidate) in 596 but not in 292
    fp_pairs = []   # (door, candidate) in 292 but not in 596
    for di, d in enumerate(doors):
        p = _exact_point((Fraction(d["point"][0]), Fraction(d["point"][1])))
        cand = [int(j) for j in tree.query(_outward_bounds(p, p))]
        incident596 = [keys[j] for j in cand
                       if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in planes[keys[j]])]
        group596 = set()
        for k in incident596:
            group596 |= reg_cover[k]
        group292 = base_doors_292[di]
        fn = sorted(group596 - group292)
        fp = sorted(group292 - group596)
        for c in fn:
            fn_pairs.append([di, c])
        for c in fp:
            fp_pairs.append([di, c])
        per_door.append({
            "door": di,
            "cells": [d["open_cell"], d["building_cell"]],
            "n_incident_596_regions": len(incident596),
            "group292_size": len(group292),
            "group596_size": len(group596),
            "false_negative_candidates": fn,
            "false_positive_candidates": fp,
            "groups_agree": group292 == group596,
        })

    disagree = [x for x in per_door if not x["groups_agree"]]
    report = {
        "doors": 100,
        "doors_group_disagree": len(disagree),
        "disagreeing_doors": [{"door": x["door"], "cells": x["cells"],
                               "fn": x["false_negative_candidates"],
                               "fp": x["false_positive_candidates"]} for x in disagree],
        "total_false_negative_pairs": len(fn_pairs),
        "total_false_positive_pairs": len(fp_pairs),
        "false_positive_pairs": fp_pairs[:50],
        "false_negative_candidates_distinct": sorted({c for _, c in fn_pairs}),
        "per_door": per_door,
    }
    (OUT / "doorway-audit.json").write_text(json.dumps(report, indent=1))
    print("doors disagreeing 292 vs 596:", report["doors_group_disagree"])
    for x in disagree:
        print("  door", x["door"], x["cells"], "false-neg", x["false_negative_candidates"],
              "false-pos", x["false_positive_candidates"])
    print("distinct FN candidates:", report["false_negative_candidates_distinct"])
    print("total FP pairs:", report["total_false_positive_pairs"])


if __name__ == "__main__":
    main()
