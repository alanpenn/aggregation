"""Required figures for the canonical restoration (identical world extents for settlement
comparisons; no substitute/regenerated building geometry).

1 Flat40 596 maximal convex spaces; 2 Flat40 certified 28-line map; 3 Hill40 approximate
cover; 4 Hill40 exact cover; 5 Hill40 canonical best-found map; 6 Hill40 topology-optimised
map; 7 selected-line identity change; 8 doorway topological-depth distributions.
"""
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1/scripts"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from shapely import from_wkb

OUT = Path(ROOT) / "diagnostics/strict-generalisation/canonical-axial-restoration-1"
FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)
DATA = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data"
FACE = DATA / "strict-generalisation/facewise-1"
XT = DATA / "strict-generalisation/cross-terrain-constructive-1"

REF28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991, 1064,
         1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


def _xy(pts):
    return [(float(Fraction(a)), float(Fraction(b))) for a, b in pts]


def buildings(settlement):
    polys = {}
    for k, wkb in settlement["polygons_wkb"].items():
        polys[int(k)] = from_wkb(wkb)
    return polys


def draw_frame(ax, polys, extent, title):
    ax.set(xlim=(extent[0], extent[2]), ylim=(extent[1], extent[3]), aspect="equal")
    ax.set_title(title, loc="left", fontsize=9)
    ax.set_axis_off()
    collections = [list(p.exterior.coords) for p in polys.values() if p.geom_type == "Polygon"]
    ax.add_collection(PolyCollection(collections, facecolors="#e9e4dc", edgecolors="#b7ab9b",
                                     linewidths=0.25, zorder=1))


def extent_of(polys):
    xs = [x for p in polys.values() for x in (p.bounds[0], p.bounds[2])]
    ys = [y for p in polys.values() for y in (p.bounds[1], p.bounds[3])]
    return (min(xs), min(ys), max(xs), max(ys))


def regions_layer(ax, records):
    shapes = [_xy(r["vertices"]) for r in records]
    ax.add_collection(PolyCollection(shapes, facecolors="#7fb2d6", edgecolors="#2f6f95",
                                     linewidths=0.2, alpha=0.32, zorder=2))


def lines_layer(ax, pool, ids, color="#b62e47", width=0.9, z=4):
    segs = [(tuple(map(float, pool[i].start)), tuple(map(float, pool[i].end))) for i in ids]
    ax.add_collection(LineCollection(segs, colors=color, linewidths=width, zorder=z))


def load_hill():
    refs = {k: v["record"] for k, v in json.loads((XT / "inputs.json").read_text())["hill-40"]["records"].items()}
    settlement = json.loads((FACE / "records" / refs["settlement"] / "output.json").read_text())
    candidates = json.loads((FACE / "records" / refs["candidates"] / "output.json").read_text())
    return settlement, candidates


def load_flat():
    import experiments.kilo._common as C
    inputs = C.load_inputs()
    pool = C.load_lines().candidates
    reg = json.load(open("research/flat40/maximal-regions.json"))["regions"]
    return inputs["settlement"], pool, reg


def fig_flat40_cover():
    settlement, pool, reg = load_flat()
    polys = buildings(settlement)
    ext = extent_of(polys)
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, "Flat 40 — exact 596 proved_global maximal convex spaces")
    regions_layer(ax, [{"vertices": [[Fraction(a), Fraction(b)] for a, b in v["vertices"]]}
                       for v in reg.values()])
    fig.tight_layout(); fig.savefig(FIG / "01_flat40_596_maximal_convex_spaces.png", dpi=140)
    plt.close(fig)


def fig_flat40_28():
    settlement, pool, reg = load_flat()
    polys = buildings(settlement)
    ext = extent_of(polys)
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, "Flat 40 — certified canonical 28-line axial map (F1–F5)")
    regions_layer(ax, [{"vertices": [[Fraction(a), Fraction(b)] for a, b in v["vertices"]]}
                       for v in reg.values()])
    lines_layer(ax, pool, REF28)
    fig.tight_layout(); fig.savefig(FIG / "02_flat40_canonical_28_line_map.png", dpi=140)
    plt.close(fig)


def hill_extent(settlement):
    return extent_of(buildings(settlement))


def fig_hill_approx(ext):
    settlement, candidates = load_hill()
    polys = buildings(settlement)
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, "Hill 40 — approximate (float regions_wkb) convex cover [non-canonical]")
    shapes = [list(from_wkb(w).exterior.coords) for w in candidates["regions_wkb"].values()]
    ax.add_collection(PolyCollection(shapes, facecolors="#d9a441", edgecolors="#9c6f1e",
                                     linewidths=0.2, alpha=0.30, zorder=2))
    fig.tight_layout(); fig.savefig(FIG / "03_hill40_approximate_convex_cover.png", dpi=140)
    plt.close(fig)


def hill_cover():
    covers = [c for c in (OUT / "work").glob("hill40-cover/*/cover.json")
              if json.loads(c.read_text()).get("enumeration_complete")]
    return json.loads(covers[0].read_text()) if covers else None


def fig_hill_exact(ext):
    cover = hill_cover()
    if not cover:
        return False
    settlement, _ = load_hill()
    polys = buildings(settlement)
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, f"Hill 40 — exact proved_global maximal convex cover "
                                 f"({len(cover['regions'])} regions)")
    regions_layer(ax, list(cover["regions"].values()))
    fig.tight_layout(); fig.savefig(FIG / "04_hill40_exact_maximal_convex_cover.png", dpi=140)
    plt.close(fig)
    return True


def hill_pool():
    _, candidates = load_hill()
    from voronoi_app.exact_enumeration import exact_pool_from_dict
    return exact_pool_from_dict(candidates["pool"]).candidates


def fig_hill_maps(ext):
    sel_path = OUT / "hill40-selection-results.json"
    top_path = OUT / "hill40-topological-results.json"
    if not sel_path.exists():
        return False
    settlement, _ = load_hill()
    polys = buildings(settlement)
    pool = hill_pool()
    A = json.loads(sel_path.read_text())
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, f"Hill 40 — canonical best-found compact axial map ({A['cardinality']} lines)")
    lines_layer(ax, pool, A["selection"], color="#2f6f95")
    fig.tight_layout(); fig.savefig(FIG / "05_hill40_canonical_compact_map.png", dpi=140)
    plt.close(fig)
    if not top_path.exists():
        return True
    B = json.loads(top_path.read_text())
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, f"Hill 40 — topologically optimised same-cardinality map "
                                 f"({B['optimised']['cardinality']} lines)")
    lines_layer(ax, pool, B["optimised"]["selection"], color="#1d7a4a")
    fig.tight_layout(); fig.savefig(FIG / "06_hill40_topologically_optimised_map.png", dpi=140)
    plt.close(fig)
    keep = set(A["selection"]) & set(B["optimised"]["selection"])
    outl = set(A["selection"]) - set(B["optimised"])
    inl = set(B["optimised"]["selection"]) - set(A["selection"])
    fig, ax = plt.subplots(figsize=(8, 8))
    draw_frame(ax, polys, ext, "Hill 40 — selected-line identity change (out=red, in=green, kept=grey)")
    lines_layer(ax, pool, sorted(keep), color="#888888", width=0.7)
    lines_layer(ax, pool, sorted(outl), color="#b62e47", width=1.3, z=5)
    lines_layer(ax, pool, sorted(inl), color="#1d7a4a", width=1.3, z=6)
    fig.tight_layout(); fig.savefig(FIG / "07_hill40_line_identity_change.png", dpi=140)
    plt.close(fig)
    return True


def fig_depth_distributions():
    sel_path = OUT / "hill40-selection-results.json"
    top_path = OUT / "hill40-topological-results.json"
    if not sel_path.exists():
        return False
    A = json.loads(sel_path.read_text())
    da = A["topology"]["md_doorway_distribution"]
    fig, ax = plt.subplots(figsize=(7, 4))
    da = {int(k): v for k, v in da.items()}
    labels = sorted(set(da) | ({int(k) for k in json.loads(top_path.read_text())["optimised"]["topology"]["md_doorway_distribution"]} if top_path.exists() else set()))
    wa = [da.get(k, 0) for k in labels]
    xs = range(len(labels))
    ax.bar([x - 0.2 for x in xs], wa, width=0.4, label=f"best-found (md={A['topology']['md_doorway']:.3f})")
    if top_path.exists():
        B = json.loads(top_path.read_text())
        db = {int(k): v for k, v in B["optimised"]["topology"]["md_doorway_distribution"].items()}
        wb = [db.get(k, 0) for k in labels]
        ax.bar([x + 0.2 for x in xs], wb, width=0.4, label=f"optimised (md={B['optimised']['topology']['md_doorway']:.3f})")
    ax.set_xticks(list(xs)); ax.set_xticklabels(labels)
    ax.set_xlabel("doorway-pair line-change depth"); ax.set_ylabel("pair count")
    ax.set_title("Hill 40 — fixed-doorway topological depth distribution (4,950 pairs)", loc="left", fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "08_hill40_doorway_depth_distribution.png", dpi=140)
    plt.close(fig)
    return True


def main():
    fig_flat40_cover()
    fig_flat40_28()
    settlement, _ = load_hill()
    ext = hill_extent(settlement)
    fig_hill_approx(ext)
    exact = fig_hill_exact(ext)
    maps = fig_hill_maps(ext) if exact else False
    dist = fig_depth_distributions() if maps else False
    print(json.dumps({"flat40_cover": True, "flat40_28": True, "hill_approx": True,
                      "hill_exact": exact, "hill_maps": maps, "hill_depth_dist": dist}))


if __name__ == "__main__":
    main()
