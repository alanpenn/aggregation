"""Lightweight geometry loader + renderer for the 30-case visual inspection atlas.

Loads settlement (buildings + building numbers), exact maximal convex regions (from the exact
cover), and the saved final lexicographic selection geometry. Does NOT rebuild the canonical
problem or rerun optimisation. Exact geometry (Fraction vertices/line endpoints) only.
"""
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "src"))
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1/scripts"))
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"))

RES = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1/results"
MS_BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
S40_BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 40, 42, 101, 202]

TERRAIN_LABEL = {
    "flat": "Flat", "hill": "Hill", "ridge": "Ridge", "shoulder": "Shoulder",
    "converging_valleys": "Converging Valleys", "twin_peaks": "Twin Peaks",
}


def _fx(pair):
    return (float(Fraction(pair[0])), float(Fraction(pair[1])))


def _load_inputs(terrain, seed, result):
    """Return (settlement, candidates_pool_dict). candidates_pool_dict is the exact pool dict."""
    key = f"{terrain}-{seed}"
    prov = result["provenance"]
    src = prov["source"]

    if src == "multiseed-regenerated-from-frozen-config":
        reg = MS_BASE / key / "regenerated-inputs"
        settlement = json.load(open(reg / "settlement.json"))
        candidates = json.load(open(reg / "candidates.json"))
        return settlement, candidates

    if src == "multiseed-frozen-archive":
        import ms_inputs as MI
        inputs, _ = MI.resolve(terrain, seed, MS_BASE / key)
        return inputs["settlement"], inputs["candidates"]

    if src == "seed40-reference-optimised":
        import terrain_inputs as TI
        inputs, _ = TI.load_terrain(key)
        return inputs["settlement"], inputs["candidates"]

    if src == "hill40-historical-optimised-32":
        import canonical_core_restored as core
        inp, _ = core.hill40_inputs()
        return inp["settlement"], inp["candidates"]

    if src == "flat40-supplementary-optimised-28":
        import experiments.kilo._common as C
        inp = C.load_inputs()
        return inp["settlement"], inp["candidates"]

    raise ValueError(f"unknown source {src} for {key}")


def load_case_geometry(terrain, seed):
    """Return dict with buildings (polygons + numbers), regions (exact shapes), lines (final)."""
    key = f"{terrain}-{seed}"
    result = json.load(open(RES / f"{key}.json"))
    settlement, candidates = _load_inputs(terrain, seed, result)

    # buildings: polygons_wkb filtered to building_labels; label = building number
    from shapely import from_wkb
    polygons_wkb = settlement["polygons_wkb"]
    building_labels = settlement.get("building_labels", {})
    buildings = []
    for k, num in building_labels.items():
        poly = from_wkb(polygons_wkb[k])
        rp = poly.representative_point()
        buildings.append({"number": int(num), "poly": poly, "label_xy": (rp.x, rp.y)})

    # exact maximal convex regions from the cover recorded in provenance
    cover_path = Path(ROOT) / result["provenance"]["cover"]
    cover = json.load(open(cover_path))
    regions = []
    for row in cover["regions"].values():
        regions.append([_fx(v) for v in row["vertices"]])

    # final selected axial lines: exact pool via the same constructor the canonical problem uses
    from voronoi_app.exact_enumeration import exact_pool_from_dict
    pool = exact_pool_from_dict(candidates["pool"])
    final_sel = result["final"]["selection"]
    lines = []
    for i in final_sel:
        L = pool.candidates[i]
        lag = [float(L.start[0]), float(L.start[1]), float(L.end[0]), float(L.end[1])]
        lines.append(tuple(lag))

    return {
        "terrain": terrain, "seed": seed, "key": key,
        "final_cardinality": result["final"]["cardinality"],
        "required_rank": result["problem"]["required_rank"],
        "final_md_doorway": result["final"]["md_doorway"],
        "buildings": buildings, "regions": regions, "lines": lines,
    }


def extent_of(buildings):
    xs = [b["poly"].bounds[0] for b in buildings] + [b["poly"].bounds[2] for b in buildings]
    ys = [b["poly"].bounds[1] for b in buildings] + [b["poly"].bounds[3] for b in buildings]
    return (min(xs), min(ys), max(xs), max(ys))


def render(geom, ax, *, title=True, fontscale=1.0):
    from matplotlib.collections import LineCollection, PolyCollection
    ext = extent_of(geom["buildings"])
    ax.set_xlim(ext[0] - 2, ext[2] + 2)
    ax.set_ylim(ext[1] - 2, ext[3] + 2)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_facecolor("white")

    # exact maximal convex regions, subtle outlines
    if geom["regions"]:
        ax.add_collection(PolyCollection(geom["regions"], facecolors="none",
                                         edgecolors="#9fc4dd", linewidths=0.25, alpha=0.55, zorder=1))
    # building footprints
    bpolys = [list(b["poly"].exterior.coords) for b in geom["buildings"] if b["poly"].geom_type == "Polygon"]
    ax.add_collection(PolyCollection(bpolys, facecolors="#d9d4cc", edgecolors="#8f8576",
                                     linewidths=0.3, zorder=2))
    # final selected axial lines, prominent
    segs = [((x0, y0), (x1, y1)) for (x0, y0, x1, y1) in geom["lines"]]
    ax.add_collection(LineCollection(segs, colors="#b3201e", linewidths=1.6, zorder=4))
    # building numbers
    fs = 4.2 * fontscale
    for b in geom["buildings"]:
        x, y = b["label_xy"]
        ax.text(x, y, str(b["number"]), fontsize=fs, ha="center", va="center",
                color="#1a1a1a", zorder=5)
    if title:
        ax.set_title(
            f"{TERRAIN_LABEL[geom['terrain']]} — seed {geom['seed']}\n"
            f"{geom['final_cardinality']} lines · required rank {geom['required_rank']} · "
            f"doorway md {geom['final_md_doorway']:.4f}",
            loc="left", fontsize=9)
