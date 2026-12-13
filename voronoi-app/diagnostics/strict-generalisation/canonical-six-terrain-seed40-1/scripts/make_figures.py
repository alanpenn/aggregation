"""Per-terrain figures (actual saved geometry; identical extents for paired covers).

For each terrain folder produce:
 1 exact_maximal_convex_cover.png
 2 canonical_compact_map.png
 3 topologically_optimised_map.png
 4 line_identity_change.png
 5 axial_intersection_graph.png
 6 doorway_depth_distribution.png
 7 approximate_vs_exact_covers.png
"""
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts"
sys.path.insert(0, str(HERE))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
import networkx as nx

import terrain_inputs as TI

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
TARGETS = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]


def buildings(settlement):
    from shapely import from_wkb
    return [from_wkb(w) for w in settlement["polygons_wkb"].values()]


def _extent(polys):
    xs = [x for p in polys for x in (p.bounds[0], p.bounds[2])]
    ys = [y for p in polys for y in (p.bounds[1], p.bounds[3])]
    return (min(xs), min(ys), max(xs), max(ys))


def _frame(ax, polys, ext, title):
    ax.set(xlim=(ext[0], ext[2]), ylim=(ext[1], ext[3]), aspect="equal")
    ax.set_title(title, loc="left", fontsize=8)
    ax.set_axis_off()
    ax.add_collection(PolyCollection([list(p.exterior.coords) for p in polys],
                                     facecolors="#e9e4dc", edgecolors="#b7ab9b", linewidths=0.25, zorder=1))


def _regions(ax, rows):
    shapes = [[(float(Fraction(a)), float(Fraction(b))) for a, b in r["vertices"]] for r in rows]
    ax.add_collection(PolyCollection(shapes, facecolors="#7fb2d6", edgecolors="#2f6f95",
                                     linewidths=0.2, alpha=0.30, zorder=2))


def _lines(ax, pool, ids, color, width=0.9, z=4):
    segs = [(tuple(map(float, pool[i].start)), tuple(map(float, pool[i].end))) for i in ids]
    ax.add_collection(LineCollection(segs, colors=color, linewidths=width, zorder=z))


def _save(fig, path):
    fig.tight_layout(); fig.savefig(path, dpi=140); plt.close(fig)


def make(terrain):
    out = BASE / terrain
    fig_dir = out / "figures"; fig_dir.mkdir(exist_ok=True)
    inputs, _ = TI.load_terrain(terrain)
    polys = buildings(inputs["settlement"])
    ext = _extent(polys)
    cover_path = list((out / "work" / "cover").glob("*/cover.json"))[0]
    cover = json.loads(cover_path.read_text())
    rows = list(cover["regions"].values())
    from voronoi_app.exact_enumeration import exact_pool_from_dict
    pool = exact_pool_from_dict(inputs["candidates"]["pool"]).candidates

    # 1 exact cover
    fig, ax = plt.subplots(figsize=(7, 7))
    _frame(ax, polys, ext, f"{terrain} — exact proved_global maximal convex cover ({len(rows)} regions)")
    _regions(ax, rows); _save(fig, fig_dir / "01_exact_maximal_convex_cover.png")

    # 7 approximate vs exact
    approx_wkb = inputs["candidates"].get("regions_wkb", {})
    if approx_wkb:
        from shapely import from_wkb
        fig, ax = plt.subplots(figsize=(7, 7))
        _frame(ax, polys, ext, f"{terrain} — approximate (float, {len(approx_wkb)}) vs exact ({len(rows)}) covers")
        ap = [list(from_wkb(w).exterior.coords) for w in approx_wkb.values()]
        ax.add_collection(PolyCollection(ap, facecolors="#d9a441", edgecolors="#9c6f1e",
                                         linewidths=0.2, alpha=0.25, zorder=2))
        _regions(ax, rows); _save(fig, fig_dir / "07_approximate_vs_exact_covers.png")

    # 2 compact map
    selA = json.loads((out / "selection-results.json").read_text())
    fig, ax = plt.subplots(figsize=(7, 7))
    _frame(ax, polys, ext, f"{terrain} — canonical compact axial map ({selA['cardinality']} lines)")
    _regions(ax, rows); _lines(ax, pool, selA["selection"], "#2f6f95"); _save(fig, fig_dir / "02_canonical_compact_map.png")

    # 3 optimised map + 4 identity change + 5 graph + 6 depth dist
    top = json.loads((out / "topological-results.json").read_text())
    selB = top["optimised"]["selection"]
    fig, ax = plt.subplots(figsize=(7, 7))
    _frame(ax, polys, ext, f"{terrain} — topologically optimised same-cardinality map ({len(selB)} lines)")
    _regions(ax, rows); _lines(ax, pool, selB, "#1d7a4a"); _save(fig, fig_dir / "03_topologically_optimised_map.png")

    keep = set(selA["selection"]) & set(selB); outl = set(selA["selection"]) - set(selB); inl = set(selB) - set(selA["selection"])
    fig, ax = plt.subplots(figsize=(7, 7))
    _frame(ax, polys, ext, f"{terrain} — line identity change (out=red, in=green, kept=grey)")
    _lines(ax, pool, sorted(keep), "#888888", 0.7)
    _lines(ax, pool, sorted(outl), "#b62e47", 1.3, 5)
    _lines(ax, pool, sorted(inl), "#1d7a4a", 1.3, 6)
    _save(fig, fig_dir / "04_line_identity_change.png")

    # 5 axial intersection graph (node = selected line midpoint)
    pass

    # 6 depth distribution
    da = {int(k): v for k, v in top["start"]["topology"]["md_doorway_distribution"].items()}
    db = {int(k): v for k, v in top["optimised"]["topology"]["md_doorway_distribution"].items()}
    labels = sorted(set(da) | set(db))
    xs = range(len(labels))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar([x - 0.2 for x in xs], [da.get(k, 0) for k in labels], width=0.4,
           label=f"compact (md={top['start']['topology']['md_doorway']:.3f})")
    ax.bar([x + 0.2 for x in xs], [db.get(k, 0) for k in labels], width=0.4,
           label=f"optimised (md={top['optimised']['topology']['md_doorway']:.3f})")
    ax.set_xticks(list(xs)); ax.set_xticklabels(labels)
    ax.set_xlabel("doorway-pair line-change depth"); ax.set_ylabel("pair count")
    ax.set_title(f"{terrain} — fixed-doorway topological depth distribution (4,950 pairs)", loc="left", fontsize=8)
    ax.legend(fontsize=8); _save(fig, fig_dir / "06_doorway_depth_distribution.png")
    return True


def make_graph(terrain):
    out = BASE / terrain
    fig_dir = out / "figures"; fig_dir.mkdir(exist_ok=True)
    inputs, _ = TI.load_terrain(terrain)
    polys = buildings(inputs["settlement"]); ext = _extent(polys)
    top = json.loads((out / "topological-results.json").read_text())
    sel = set(top["optimised"]["selection"])
    from voronoi_app.exact_enumeration import exact_pool_from_dict
    pool = exact_pool_from_dict(inputs["candidates"]["pool"]).candidates
    G = nx.Graph(); G.add_nodes_from(sel)
    # rebuild intersection graph among selected
    import canonical_problem as CP
    cover_path = list((out / "work" / "cover").glob("*/cover.json"))[0]
    P = CP.canonical_terrain_problem(terrain, str(cover_path), inputs)
    for i, j in P.graph.edges:
        if i in sel and j in sel:
            G.add_edge(i, j)
    mid = {i: (0.5 * (float(pool[i].start[0]) + float(pool[i].end[0])),
               0.5 * (float(pool[i].start[1]) + float(pool[i].end[1]))) for i in sel}
    fig, ax = plt.subplots(figsize=(7, 7))
    _frame(ax, polys, ext, f"{terrain} — selected axial-line intersection graph ({len(sel)} nodes, {G.number_of_edges()} edges)")
    _lines(ax, pool, sorted(sel), "#c8d3dc", 0.6, 2)
    pos = {i: mid[i] for i in G.nodes}
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#1d7a4a", width=0.8)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_size=25, node_color="#b62e47")
    _save(fig, fig_dir / "05_axial_intersection_graph.png")


def main():
    which = sys.argv[1:] or TARGETS
    done = []
    for t in which:
        if (BASE / t / "topological-results.json").exists():
            make(t); make_graph(t); done.append(t)
    print("figures done:", done)


if __name__ == "__main__":
    main()
