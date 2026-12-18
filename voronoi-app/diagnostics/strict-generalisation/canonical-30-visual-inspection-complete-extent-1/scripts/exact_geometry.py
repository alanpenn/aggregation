"""Complete-extent geometry loader for the 30-case visual inspection atlas.

Reuses the existing quick-1 plot_geometry loader for building footprints, building numbers and
exact maximal convex regions, but returns the final selected axial segments with their EXACT
stored (Fraction) endpoints so that intersection tests can use the codebase's exact routine
(voronoi_app.angular._intersections).

Rendering-only: no settlement/region/pool regeneration, no selection/optimisation, no F1-F5.
"""
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
QUICK1_SCRIPTS = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-visual-inspection-quick-1/scripts"
for p in (ROOT, str(Path(ROOT) / "src"), str(QUICK1_SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

import plot_geometry as PQ  # existing loader for buildings/regions + input resolution
from voronoi_app.exact_enumeration import exact_pool_from_dict

RES = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1/results"
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 40, 42, 101, 202]
TERRAIN_LABEL = PQ.TERRAIN_LABEL


def load_case_exact(terrain, seed):
    """Return geometry dict with exact Fraction endpoints for the final selected segments."""
    key = f"{terrain}-{seed}"
    result = json.load(open(RES / f"{key}.json"))
    settlement, candidates = PQ._load_inputs(terrain, seed, result)

    # exact maximal convex regions (as in the quick-1 loader -> float polygon rings for drawing)
    cover_path = Path(ROOT) / result["provenance"]["cover"]
    cover = json.load(open(cover_path))
    regions = [[PQ._fx(v) for v in row["vertices"]] for row in cover["regions"].values()]

    # building footprints + original building numbers
    from shapely import from_wkb
    polygons_wkb = settlement["polygons_wkb"]
    building_labels = settlement.get("building_labels", {})
    buildings = []
    for k, num in building_labels.items():
        poly = from_wkb(polygons_wkb[k])
        rp = poly.representative_point()
        buildings.append({"number": int(num), "poly": poly, "label_xy": (rp.x, rp.y)})

    # final selected axial lines with EXACT Fraction endpoints
    pool = exact_pool_from_dict(candidates["pool"])
    final_sel = result["final"]["selection"]
    exact_lines = []
    for cid in final_sel:
        L = pool.candidates[cid]
        exact_lines.append({
            "candidate_id": int(cid),
            "start": (L.start[0], L.start[1]),   # Fraction pairs
            "end": (L.end[0], L.end[1]),
        })
    # float endpoints for drawing (exact values converted to float, no rounding of source)
    drawn_lines = [((float(c["start"][0]), float(c["start"][1])),
                    (float(c["end"][0]), float(c["end"][1]))) for c in exact_lines]

    return {
        "terrain": terrain, "seed": seed, "key": key,
        "final_cardinality": result["final"]["cardinality"],
        "required_rank": result["problem"]["required_rank"],
        "final_md_doorway": result["final"]["md_doorway"],
        "final_selection": list(final_sel),
        "buildings": buildings, "regions": regions,
        "exact_lines": exact_lines, "drawn_lines": drawn_lines,
        "source": str(RES / f"{key}.json"),
    }


def building_bbox(buildings):
    xs = [b["poly"].bounds[0] for b in buildings] + [b["poly"].bounds[2] for b in buildings]
    ys = [b["poly"].bounds[1] for b in buildings] + [b["poly"].bounds[3] for b in buildings]
    return (min(xs), min(ys), max(xs), max(ys))


def lines_bbox(exact_lines):
    xs = []; ys = []
    for L in exact_lines:
        for pt in (L["start"], L["end"]):
            xs.append(float(pt[0])); ys.append(float(pt[1]))
    return (min(xs), min(ys), max(xs), max(ys))


def old_extent(geom):
    """The previous atlas extent (quick-1 plot_geometry.render): building bbox + 2."""
    b = building_bbox(geom["buildings"])
    return (b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2)


def revised_extent(geom, margin_frac=0.05):
    """Union of building bbox and selected-segment bbox, plus a margin of at least 5% of the
    larger map dimension on every side."""
    bb = building_bbox(geom["buildings"])
    lb = lines_bbox(geom["exact_lines"])
    x0, y0 = min(bb[0], lb[0]), min(bb[1], lb[1])
    x1, y1 = max(bb[2], lb[2]), max(bb[3], lb[3])
    w, h = x1 - x0, y1 - y0
    m = margin_frac * max(w, h)
    return (x0 - m, y0 - m, x1 + m, y1 + m)
