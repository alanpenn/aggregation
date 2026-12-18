"""Complete-extent renderer for the 30-case visual inspection atlas.

Drawing conventions preserved from the previous atlas: white background, light grey building
footprints with original building numbers, final selected axial lines in prominent red, exact
maximal convex regions in faint blue, equal aspect, clear title/metrics. No axial candidate IDs
or line reference numbers are labelled. Plotting extent is the union of the building bbox and
the full selected-segment bbox plus a >=5% margin of the larger map dimension on every side, so
no selected segment or intersection is clipped.
"""
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-visual-inspection-complete-extent-1"
sys.path.insert(0, str(HERE / "scripts"))

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"   # building numbers as editable <text> in SVG
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection

import exact_geometry as EG

LINE_COLOR = "#b3201e"
LINE_WIDTH = 1.6
BLDG_FACE = "#d9d4cc"
BLDG_EDGE = "#8f8576"
REGION_EDGE = "#9fc4dd"
INTERSECTION_COLOR = "#000000"


def _draw(geom, ax, *, extent=None, fontsize=4.2, line_width=LINE_WIDTH,
          intersection_marker=False, intersections=None, title=True, title_size=9):
    extent = extent if extent is not None else EG.revised_extent(geom)
    ax.set_xlim(extent[0], extent[2])
    ax.set_ylim(extent[1], extent[3])
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_facecolor("white")

    # exact maximal convex regions, faint blue outlines
    if geom["regions"]:
        ax.add_collection(PolyCollection(geom["regions"], facecolors="none",
                                         edgecolors=REGION_EDGE, linewidths=0.25, alpha=0.55, zorder=1))
    # building footprints
    bpolys = [list(b["poly"].exterior.coords) for b in geom["buildings"] if b["poly"].geom_type == "Polygon"]
    ax.add_collection(PolyCollection(bpolys, facecolors=BLDG_FACE, edgecolors=BLDG_EDGE,
                                     linewidths=0.3, zorder=2))
    # final selected axial lines, continuous and prominent
    ax.add_collection(LineCollection(geom["drawn_lines"], colors=LINE_COLOR,
                                     linewidths=line_width, zorder=4, capstyle="round"))
    # optional small dark intersection markers (individual maps only)
    if intersection_marker and intersections:
        xs = [r["point"][0] for r in intersections]
        ys = [r["point"][1] for r in intersections]
        ax.plot(xs, ys, linestyle="none", marker="o", markersize=1.1,
                markerfacecolor=INTERSECTION_COLOR, markeredgecolor="none", alpha=0.85, zorder=5)
    # building numbers (original IDs)
    for b in geom["buildings"]:
        x, y = b["label_xy"]
        ax.text(x, y, str(b["number"]), fontsize=fontsize, ha="center", va="center",
                color="#1a1a1a", zorder=6)
    if title:
        ax.set_title(
            f"{EG.TERRAIN_LABEL[geom['terrain']]} — seed {geom['seed']}\n"
            f"{geom['final_cardinality']} lines · required rank {geom['required_rank']} · "
            f"doorway md {geom['final_md_doorway']:.4f}",
            loc="left", fontsize=title_size)
    return extent


def render_individual(geom, png_path, svg_path, intersections):
    fig, ax = plt.subplots(figsize=(8.2, 8.5))
    _draw(geom, ax, fontsize=4.4, line_width=1.7, intersection_marker=True,
          intersections=intersections, title=True, title_size=10)
    fig.tight_layout()
    fig.savefig(png_path, dpi=220, facecolor="white")
    if svg_path:
        fig.savefig(svg_path, facecolor="white")
    plt.close(fig)


def render_panel(geom, ax, intersections, fontsize, line_width, title_size):
    _draw(geom, ax, fontsize=fontsize, line_width=line_width, intersection_marker=False,
          title=True, title_size=title_size)


def render_all30(geoms_by_key, intersections_by_key, png_path, svg_path=None):
    """6 terrain rows x 5 seed columns, generous spacing, each panel showing its own full extent."""
    nrows, ncols = len(EG.TERRAINS), len(EG.SEEDS)
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 9.0, nrows * 9.4))
    for ri, t in enumerate(EG.TERRAINS):
        for ci, s in enumerate(EG.SEEDS):
            key = f"{t}-{s}"
            render_panel(geoms_by_key[key], axes[ri][ci], intersections_by_key[key],
                         fontsize=4.0, line_width=1.1, title_size=10)
    fig.suptitle("Canonical 30-case — final lexicographic minimal axial maps (complete extent; "
                 "grouped by terrain, ordered by seed)", x=0.01, ha="left", fontsize=22)
    fig.tight_layout(rect=[0, 0, 1, 0.985], h_pad=2.2, w_pad=2.0)
    fig.savefig(png_path, dpi=120, facecolor="white")
    if svg_path:
        fig.savefig(svg_path, facecolor="white")
    plt.close(fig)


def render_terrain_contact(terrain, geoms_by_key, intersections_by_key, png_path):
    fig, axes = plt.subplots(1, len(EG.SEEDS), figsize=(len(EG.SEEDS) * 8.6, 8.8))
    for ci, s in enumerate(EG.SEEDS):
        key = f"{terrain}-{s}"
        render_panel(geoms_by_key[key], axes[ci], intersections_by_key[key],
                     fontsize=4.0, line_width=1.2, title_size=11)
    fig.suptitle(f"{EG.TERRAIN_LABEL[terrain]} — final lexicographic maps across 5 seeds "
                 "(complete extent)", x=0.01, ha="left", fontsize=18)
    fig.tight_layout(rect=[0, 0, 1, 0.96], w_pad=1.5)
    fig.savefig(png_path, dpi=150, facecolor="white")
    plt.close(fig)
