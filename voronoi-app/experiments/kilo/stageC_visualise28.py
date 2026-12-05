"""Visualisation of the certified 28-line Flat 40 axial map.

Read-only. Loads the frozen settlement/domain and the exact 28 candidate IDs from
certificate-28.json. Renders four figures as SVG and PNG using the project rendering
utilities (syntax_colours.SyntaxScale for the integration scale; the same
grey-buildings / white-space convention as render.fig_certified_axial_map).

No geometry, candidate pools or certified selections are modified.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from experiments.kilo import _common as C
from voronoi_app.batch_methods import _domain, _settlement
from voronoi_app.exact_axial import candidate_graph, _segment_graph, _intersections
from voronoi_app.syntax_colours import SyntaxScale, masked_values
from voronoi_app.angular import _direction

OUT = C.BASE / "convex-nerve-1" / "stageC" / "figures"
CERT = json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())
SEL28 = CERT["selection"]


def new_fig(w=10, h=10):
    fig = Figure(figsize=(w, h), layout="constrained")
    FigureCanvasAgg(fig)
    return fig


def draw_plan(ax, opened, occupied, *, highlight=None, selected=None, title=""):
    ax.set_facecolor("white")
    for polygon in opened.values():
        x, y = polygon.exterior.xy
        ax.fill(x, y, facecolor="white", edgecolor="#e2e2e2", linewidth=0.3, zorder=0)
    for polygon in occupied.values():
        x, y = polygon.exterior.xy
        ax.fill(x, y, facecolor="#9aa0a6", edgecolor="#5f6368", linewidth=0.4, zorder=1)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=12)


def seg(line):
    return [(float(line.start[0]), float(line.start[1])),
            (float(line.end[0]), float(line.end[1]))]


def save(fig, stem):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=200, bbox_inches="tight")
    print("wrote", OUT / f"{stem}.svg", "and .png")


def main():
    inputs = C.load_inputs()
    opened, occupied, accessible, B = _domain(inputs)
    pool = C.load_lines().candidates
    sel = set(SEL28)
    H, _ = C.selected("29-H")
    H = set(H)
    # 29-H lines are a subset of the full pool by ID; recover actual line objects
    h_lines = [pool[i] for i in sorted(H)]
    sel_lines = [pool[i] for i in sorted(sel)]

    # ---- Figure 1: clean plan, grey buildings, white space, 28 lines red
    fig = new_fig(10, 10)
    ax = fig.subplots()
    draw_plan(ax, opened, occupied, title="Flat 40 — certified 28-line axial map")
    ax.add_collection(LineCollection([seg(l) for l in sel_lines], colors="#e02020",
                                     linewidths=1.6, zorder=3))
    ax.autoscale_view()
    save(fig, "01-28-line-plan")

    # ---- Figure 2: 29-H vs 28, highlight removed candidate 1054
    removed = sorted(H - sel)
    fig = new_fig(20, 10)
    ax1, ax2 = fig.subplots(1, 2)
    draw_plan(ax1, opened, occupied, title="29-H (29 lines)")
    ax1.add_collection(LineCollection([seg(l) for l in h_lines], colors="#e02020",
                                      linewidths=1.5, zorder=3))
    if 1054 in H:
        ax1.add_collection(LineCollection([seg(pool[1054])], colors="#0050ff",
                                          linewidths=3.0, zorder=4))
    draw_plan(ax2, opened, occupied, title="28-line map (1054 removed)")
    ax2.add_collection(LineCollection([seg(l) for l in sel_lines], colors="#e02020",
                                      linewidths=1.5, zorder=3))
    if 1054 in H:
        ax2.add_collection(LineCollection([seg(pool[1054])], colors="#0050ff",
                                          linewidths=1.2, linestyles="dashed", zorder=4, alpha=0.7))
    ax1.autoscale_view(); ax2.autoscale_view()
    fig.suptitle("Removed candidate 1054 shown in blue", fontsize=12)
    save(fig, "02-29H-vs-28-removed-1054")

    # ---- Figure 3: axial segment network (noded) + intersection nodes
    fig = new_fig(10, 10)
    ax = fig.subplots()
    draw_plan(ax, opened, occupied, title="28-line axial segment network (noded)")
    ax.add_collection(LineCollection([seg(l) for l in sel_lines], colors="#b0b0b0",
                                     linewidths=1.0, zorder=2))
    graph = _segment_graph(sel_lines)
    # draw each noded segment
    gsegs = [((float(a[0]), float(a[1])), (float(b[0]), float(b[1]))) for a, b in graph.edges]
    ax.add_collection(LineCollection(gsegs, colors="#e02020", linewidths=1.6, zorder=3))
    nodes = np.array([(float(n[0]), float(n[1])) for n in graph.nodes])
    deg = np.array([graph.degree[n] for n in graph.nodes])
    ax.scatter(nodes[:, 0], nodes[:, 1], s=np.where(deg > 2, 28, 9),
               c="#0050ff", edgecolor="white", linewidth=0.4, zorder=4)
    ax.autoscale_view()
    ax.set_title(f"28-line segment network: {graph.number_of_nodes()} nodes, "
                 f"{graph.number_of_edges()} segments", fontsize=11)
    save(fig, "03-28-line-segment-network")

    # ---- Figure 4: integration-coloured 28-line map (standard blue-red scale)
    G = candidate_graph(sel_lines)
    n = G.number_of_nodes()
    integration = {}
    for node in G.nodes:
        lengths = nx.single_source_shortest_path_length(G, node)
        mean_depth = sum(lengths.values()) / max(n - 1, 1)
        integration[node] = 1.0 / (mean_depth + 1.0)
    values = [integration[i] for i in range(len(sel_lines))]
    scale = SyntaxScale(values)
    fig = new_fig(10, 10)
    ax = fig.subplots()
    draw_plan(ax, opened, occupied, title="28-line map — axial integration")
    coll = LineCollection([seg(l) for l in sel_lines], cmap=scale.cmap, norm=scale.norm,
                          linewidths=2.4, zorder=3)
    coll.set_array(masked_values(values))
    ax.add_collection(coll)
    scale.colorbar(fig, ax, "Integration (1 / (mean depth + 1))", shrink=0.75)
    ax.autoscale_view()
    save(fig, "04-28-line-integration")

    print("done")


if __name__ == "__main__":
    main()
