"""Hill 40 cardinality/topology alternation: scientific figures.

Renders the 592 exact maximal convex spaces (from the frozen exact cover) alongside axial
lines, with identical world extents and original building footprints. Uses exact geometry
(fractional cover vertices; frozen pool lines). No approximate cover, no regenerated geometry.
"""
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, str(Path(ROOT) / "diagnostics/strict-generalisation/"
                           "hill40-cardinality-topology-alternation-1/scripts"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from shapely import from_wkb

import hill_engine as H

OUT = Path(ROOT) / "diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1"
FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)


def _xy(pts):
    return [(float(Fraction(a)), float(Fraction(b))) for a, b in pts]


def load_all():
    P, fps = H.load_problem()
    cov = json.load(open(H.COVER_PATH))
    region_shapes = [_xy(r["vertices"]) for r in cov["regions"].values()]
    settlement = P.inputs["settlement"]
    polys = {int(k): from_wkb(w) for k, w in settlement["polygons_wkb"].items()}
    return P, fps, region_shapes, polys


def extent_of(polys, region_shapes):
    xs = [x for p in polys.values() for x in (p.bounds[0], p.bounds[2])]
    ys = [y for p in polys.values() for y in (p.bounds[1], p.bounds[3])]
    for shp in region_shapes:
        xs += [x for x, y in shp]
        ys += [y for x, y in shp]
    return (min(xs), min(ys), max(xs), max(ys))


def frame(ax, polys, extent, title):
    ax.set(xlim=(extent[0], extent[2]), ylim=(extent[1], extent[3]), aspect="equal")
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_axis_off()
    coll = [list(p.exterior.coords) for p in polys.values() if p.geom_type == "Polygon"]
    ax.add_collection(PolyCollection(coll, facecolors="#e9e4dc", edgecolors="#b7ab9b",
                                     linewidths=0.25, zorder=1))


def regions_layer(ax, region_shapes):
    ax.add_collection(PolyCollection(region_shapes, facecolors="#7fb2d6", edgecolors="#2f6f95",
                                     linewidths=0.2, alpha=0.30, zorder=2))


def lines_layer(ax, P, ids, color="#b62e47", width=1.2, z=4):
    segs = [(tuple(map(float, P.lines[i].start)), tuple(map(float, P.lines[i].end))) for i in ids]
    ax.add_collection(LineCollection(segs, colors=color, linewidths=width, zorder=z))


def seg(P, i):
    return (tuple(map(float, P.lines[i].start)), tuple(map(float, P.lines[i].end)))


def build():
    P, fps, region_shapes, polys = load_all()
    extent = extent_of(polys, region_shapes)
    a = json.load(open(OUT / "algorithm-a-results.json"))
    b = json.load(open(OUT / "algorithm-b-results.json"))
    c = json.load(open(OUT / "algorithm-c-results.json"))
    dep = json.load(open(OUT / "depth-opt-28-results.json"))

    compact = H.COMPACT32
    optimised = H.OPTIMISED32
    a_final = a["final"]["selection"]
    b_final = b["final"]["selection"]

    # 1: exact convex spaces + compact 32
    fig, ax = plt.subplots(figsize=(9, 9))
    frame(ax, polys, extent, "Hill 40 — 592 exact maximal convex spaces + compact 32-line map")
    regions_layer(ax, region_shapes)
    lines_layer(ax, P, compact, color="#1f4e79")
    fig.tight_layout(); fig.savefig(FIG / "01_exact_regions_compact32.png", dpi=150); plt.close(fig)

    # 2: exact convex spaces + topologically optimised 32
    fig, ax = plt.subplots(figsize=(9, 9))
    frame(ax, polys, extent, "Hill 40 — exact maximal convex spaces + topologically optimised 32-line map")
    regions_layer(ax, region_shapes)
    lines_layer(ax, P, optimised, color="#7a1f1f")
    fig.tight_layout(); fig.savefig(FIG / "02_exact_regions_topological32.png", dpi=150); plt.close(fig)

    # 3: overlay compact vs optimised
    fig, ax = plt.subplots(figsize=(9, 9))
    frame(ax, polys, extent, "Hill 40 — compact 32 vs topologically optimised 32 (overlay)")
    lines_layer(ax, P, compact, color="#1f77b4", width=1.0)
    lines_layer(ax, P, optimised, color="#d62728", width=1.0)
    ax.legend(handles=[plt.Line2D([], [], color="#1f77b4", label="compact 32"),
                       plt.Line2D([], [], color="#d62728", label="optimised 32")],
              loc="upper right", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "03_overlay_compact_vs_optimised.png", dpi=150); plt.close(fig)

    # 4: accepted cardinality reductions (the four deletions from 32 -> 28)
    removed = sorted(set(optimised) - set(a_final))
    kept = sorted(set(a_final))
    fig, ax = plt.subplots(figsize=(9, 9))
    frame(ax, polys, extent, "Hill 40 — accepted cardinality reductions (deleted lines red, kept black)")
    regions_layer(ax, region_shapes)
    lines_layer(ax, P, kept, color="#111111", width=1.1)
    lines_layer(ax, P, removed, color="#d62728", width=1.8, z=5)
    ax.legend(handles=[plt.Line2D([], [], color="#111111", label="kept (28)"),
                       plt.Line2D([], [], color="#d62728", label=f"deleted ({len(removed)}): {removed}")],
              loc="upper right", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "04_accepted_reductions.png", dpi=150); plt.close(fig)

    # 5: final best-found map (B final, depth-optimised 28) with regions
    fig, ax = plt.subplots(figsize=(9, 9))
    frame(ax, polys, extent, "Hill 40 — final best-found 28-line map + exact maximal convex-space coverage")
    regions_layer(ax, region_shapes)
    lines_layer(ax, P, b_final, color="#0b6b3a")
    fig.tight_layout(); fig.savefig(FIG / "05_final_best_found_28.png", dpi=150); plt.close(fig)

    # 6: before/after axial connectivity (compact 32 vs final 28) side by side
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))
    for ax, ids, title, col in [(axes[0], compact, "compact 32", "#1f4e79"),
                                (axes[1], b_final, "final 28", "#0b6b3a")]:
        frame(ax, polys, extent, f"Hill 40 axial network — {title}")
        lines_layer(ax, P, ids, color=col)
    fig.tight_layout(); fig.savefig(FIG / "06_before_after_connectivity.png", dpi=150); plt.close(fig)

    # 7: doorway mean-depth distributions (compact32, optimised32, A/B-28, depth-opt-28)
    fig, ax = plt.subplots(figsize=(9, 5))
    series = [("compact 32", compact, "#1f4e79"), ("optimised 32", optimised, "#d62728"),
              ("28 (card-min)", a_final, "#0b6b3a"), ("28 (depth-opt)", b_final, "#7a1f8a")]
    for label, ids, col in series:
        topo = P and H_engine_topology(P, ids)
        dist = topo["md_doorway_distribution"]
        xs = sorted(int(k) for k in dist)
        ys = [dist[str(x)] if str(x) in dist else dist.get(x, 0) for x in xs]
        ax.plot(xs, ys, marker="o", label=f"{label} (md={topo['md_doorway']:.4f})", color=col)
    ax.set_xlabel("doorway pair depth (line changes)")
    ax.set_ylabel("pair count")
    ax.set_title("Hill 40 doorway-pair depth distributions", loc="left", fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "07_doorway_depth_distributions.png", dpi=150); plt.close(fig)

    # 8: line count and doorway md through accepted sequence (B history)
    fig, ax = plt.subplots(figsize=(9, 5))
    hist = b["history"]
    steps = list(range(len(hist)))
    cards = [h["cardinality"] for h in hist]
    mds = [h["md_doorway"] for h in hist]
    ax.plot(steps, cards, marker="o", color="#0b6b3a", label="line count")
    ax.set_xlabel("history step")
    ax.set_ylabel("line count", color="#0b6b3a")
    ax2 = ax.twinx()
    ax2.plot(steps, mds, marker="s", color="#d62728", label="doorway md")
    ax2.set_ylabel("doorway mean depth", color="#d62728")
    ax.set_xticks(steps)
    ax.set_xticklabels([h["step"] for h in hist], rotation=40, ha="right", fontsize=7)
    ax.set_title("Hill 40 — line count and doorway mean depth through the accepted sequence",
                 loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / "08_sequence_lines_and_md.png", dpi=150); plt.close(fig)

    meta = {"figures": sorted(p.name for p in FIG.glob("*.png")),
            "extent": extent, "n_regions": len(region_shapes),
            "compact32": compact, "optimised32": optimised, "deleted": removed, "final28": b_final}
    json.dump(meta, open(OUT / "figures-metadata.json", "w"), indent=1)
    print("figures written:", meta["figures"])


def H_engine_topology(P, ids):
    import topological_eval as TE
    return TE.evaluate(P, sorted(ids))


if __name__ == "__main__":
    build()
