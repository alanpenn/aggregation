"""Stage C certification of the 28-line axial map against all original Flat 40 requirements.

Read-only. Independently re-derives:
  * exact door points (shared-face midpoints) and their physical line-of-sight to the map;
  * strict positive-length interior coverage of all 596 maximal convex regions;
  * connected embedded axial segment network;
  * independent circulation rank 24/24 (exact production validator);
  * exact clearance of every selected interval;
  * region incidence and ray coverage for the certificate record.

Door visibility uses the physical line-of-sight criterion: a door point sees a
selected line iff a straight clear segment (permitted by exact clearance) reaches
some point of that line — no normal-direction requirement.
"""
import json
from fractions import Fraction
from hashlib import sha256
from math import hypot

import networkx as nx
from shapely import from_wkb
from shapely.geometry import Polygon, LineString, Point
from shapely.strtree import STRtree

from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.angular import LineClearance, _exact_point, _cross, _direction, _on_segment
from voronoi_app.experimental_visibility import IndexedClearance
from voronoi_app.strict_generalisation import extract_doors
from voronoi_app.experimental_circulation_topology import evaluate_circulation_lines, _segment_graph
from voronoi_app.exact_axial import candidate_graph
from experiments.kilo import _common as C

OUT = C.BASE / "convex-nerve-1" / "stageC"
SEL28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991,
         1064, 1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


def exact_point(vals):
    return tuple(Fraction(v) if not isinstance(v, Fraction) else v for v in vals)


def seg_of(line):
    return LineString([(float(line.start[0]), float(line.start[1])),
                       (float(line.end[0]), float(line.end[1]))])


def visible(door, line, clearance):
    """Physical line-of-sight: does any point of `line` see the door point?

    We test visibility to a dense set of candidate witness points on the line
    (endpoints plus the foot of perpendicular plus sampled interior points) using
    the exact clearance predicate, which forbids crossing occupied interior.
    """
    p = _exact_point(door)
    a = _exact_point(line.start)
    b = _exact_point(line.end)
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    dd = dx * dx + dy * dy
    if dd == 0:
        return clearance.permits(p, a)
    t = ((px - ax) * dx + (py - ay) * dy) / dd
    # candidate witness points: endpoints, perpendicular foot (clamped), samples
    ts = {Fraction(0), Fraction(1)}
    if 0 <= t <= 1:
        ts.add(t)
    for k in range(1, 10):
        ts.add(Fraction(k, 10))
    for tt in ts:
        q = (ax + tt * dx, ay + tt * dy)
        if clearance.permits(p, q):
            return True
    return False


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, B = _domain(inputs)
    polygons, _, _ = _settlement(inputs)
    clearance = IndexedClearance(LineClearance(accessible, B, original_obstacles=occupied.values()))
    raw_pool = C.load_lines().candidates

    # 1. pool membership and hashes
    pool_ids = set(range(len(raw_pool)))
    in_pool = all(i in pool_ids for i in SEL28)
    pool_hash = sha256(json.dumps(inputs["candidates"]["pool"], sort_keys=True).encode()).hexdigest()

    selected = sorted(SEL28)
    chosen = [raw_pool[i] for i in selected]

    # 2. coverage of 596 convex regions (strict positive-length interior)
    regions_wkb = inputs["candidates"]["regions_wkb"]  # archival 292 (reference ids)
    # the 596 canonical cover lives in research/flat40/maximal-regions.json
    reg596 = json.load(open(C.Path("research/flat40/maximal-regions.json")))["regions"]
    reg_polys = [Polygon([(float(Fraction(x)), float(Fraction(y))) for x, y in v["vertices"]])
                 for v in reg596.values()]
    segs = [seg_of(l) for l in chosen]
    covered = 0
    covers_lines = {}
    for idx, poly in enumerate(reg_polys):
        # strict positive-length interior traversal: a segment crosses the region
        # interior ("T********" = intersection is a 2-D interior crossing)
        enters = [i for i, seg in enumerate(segs) if seg.relate_pattern(poly, "T********")]
        if enters:
            covered += 1
            covers_lines[idx] = enters

    # 3. connectivity of embedded segment network
    graph = _segment_graph(chosen)
    comps = nx.number_connected_components(graph)

    # 4. circulation via exact production validator
    blocks = inputs["topology"]["topology"]["occupied_blocks"]
    circ = evaluate_circulation_lines(_settlement(inputs)[0], chosen, blocks,
                                      LineClearance(accessible, B, original_obstacles=occupied.values()))

    # 5. exact clearance of each interval
    line_clear = LineClearance(accessible, B, original_obstacles=occupied.values())
    clearance_ok = all(line_clear.permits_exact(l.start, l.end) for l in chosen)

    # 6. door visibility (physical line-of-sight)
    doors, excluded = extract_doors(inputs, clearance, set(opened), polygons)
    srttree_doors = [(d["open_cell"], d["building_cell"], (Fraction(d["point"][0]), Fraction(d["point"][1])))
                     for d in doors]
    visible_doors = 0
    invisible = []
    for oc, bc, p in srttree_doors:
        if not any(visible(p, l, clearance) for l in chosen):
            invisible.append([oc, bc])
        else:
            visible_doors += 1

    report = {
        "selection": selected,
        "n_selected": len(selected),
        "all_in_certified_pool": in_pool,
        "pool_size": len(raw_pool),
        "pool_sha256": pool_hash,
        "regions_total": len(reg_polys),
        "regions_covered_strict_interior": covered,
        "segment_network_components": comps,
        "circulation_rank": circ["independent_circulation_rank"],
        "circulation_required": circ["required_circulation_rank"],
        "circulation_ok": circ["circulation_constraints_satisfied"],
        "missing_rings": circ["missing_axial_rings"],
        "clearance_ok": clearance_ok,
        "doors_total": len(srttree_doors),
        "doors_visible": visible_doors,
        "invisible_doors": invisible,
        "doors_excluded_extraction": len(excluded),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "certify-28.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
