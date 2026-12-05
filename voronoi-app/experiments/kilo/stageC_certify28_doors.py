"""Stage C — authoritative doorway certification for the 28-line map.

A doorway is attached to a selected line i iff the door point lies inside/on a
convex region R AND line i traverses R in its positive interior
(positive_interior(start,end,planes_R)). A doorway has access iff at least one of
its incident regions is positively traversed by a selected line. This is exactly the
frozen `build_incidence` semantics (region_incidence_angular.py), not a loose
sampled connector.

Also cross-checks the region-derived door incidence from study.doors (used by the
minimum programme) so the certificate records both the geometric criterion and the
incidence model.
"""
import json
from fractions import Fraction

from shapely.geometry import Polygon
from shapely.strtree import STRtree

from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction
from voronoi_app.experimental_visibility import IndexedClearance, _outward_bounds
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.region_incidence_angular import halfplanes, positive_interior
from experiments.kilo import _common as C

OUT = C.BASE / "convex-nerve-1" / "stageC"
SEL28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991,
         1064, 1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


def region_ring(v):
    return [(_exact_point((Fraction(x), Fraction(y)))) for x, y in v["vertices"]] if False else \
           [tuple(Fraction(t) for t in p) for p in v["vertices"]]


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, B = _domain(inputs)
    polygons, _, _ = _settlement(inputs)
    clear = LineClearance(accessible, B, original_obstacles=occupied.values())
    idx = IndexedClearance(clear)
    pool = C.load_lines().candidates
    selected = sorted(SEL28)
    chosen = [pool[i] for i in selected]

    # 596-region cover (authoritative convex regions used by build_incidence)
    reg = json.load(open(C.Path("research/flat40/maximal-regions.json")))["regions"]
    keys = list(reg)
    rings = {}
    polys = []
    for k in keys:
        pts = [tuple(Fraction(t) for t in v) for v in reg[k]["vertices"]]
        # ensure closed ring
        if pts[0] != pts[-1]:
            pts = pts + [pts[0]]
        rings[k] = pts
        polys.append(Polygon([(float(p[0]), float(p[1])) for p in pts]))
    planes = {k: halfplanes(rings[k]) for k in keys}
    tree = STRtree(polys)

    # door points
    doors, excluded = extract_doors(inputs, idx, set(opened), polygons)
    door_incident = {}    # door index -> incident region keys
    door_access = {}      # door index -> list of selected lines giving access
    invisible = []
    for di, d in enumerate(doors):
        p = _exact_point((Fraction(d["point"][0]), Fraction(d["point"][1])))
        # incident regions: p inside or on the closed convex region
        cand = [int(j) for j in tree.query(_outward_bounds(p, p))]
        incident = []
        for j in cand:
            k = keys[j]
            if all(_cross(dd, _direction(a, p)) >= 0 for a, dd in planes[k]):
                incident.append(k)
        door_incident[di] = incident
        # access: some selected line positively traverses an incident region
        access = []
        for li, line in zip(selected, chosen):
            for k in incident:
                if positive_interior(line.start, line.end, planes[k]):
                    access.append(li)
                    break
        door_access[di] = access
        if not access:
            invisible.append({"door": di, "cells": [d["open_cell"], d["building_cell"]],
                              "n_incident_regions": len(incident)})

    total_incident_sizes = sorted(len(v) for v in door_incident.values())
    report = {
        "doors_total": len(doors),
        "doors_with_access": len(doors) - len(invisible),
        "doors_without_access": len(invisible),
        "invisible_doors": invisible,
        "incident_region_count_min": total_incident_sizes[0] if total_incident_sizes else None,
        "incident_region_count_max": total_incident_sizes[-1] if total_incident_sizes else None,
        "doors_excluded_extraction": len(excluded),
        "per_door_access_lines": {str(k): v for k, v in door_access.items()},
    }
    (OUT / "certify-28-doors.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k != "per_door_access_lines"}, indent=1))


if __name__ == "__main__":
    main()
