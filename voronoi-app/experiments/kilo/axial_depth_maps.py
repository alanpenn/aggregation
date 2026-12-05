"""Vector maps for the axial-depth-reduction experiment.

Renders (SVG+PNG): 29-H axial graph with the removed line 1054 highlighted, and the
28-line axial graph coloured by per-line mean depth (lower = more integrated = warmer).
Read-only.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from experiments.kilo import _common as C
from experiments.kilo.axial_depth_experiment import build_checker, line_graph, measures
from voronoi_app.syntax_colours import SyntaxScale, masked_values

OUT = C.BASE / "axial-depth-reduction-1"
SEL28 = json.loads((C.BASE / "convex-nerve-1" / "stageC" / "certificate-28.json").read_text())["selection"]


def seg(line):
    return [(float(line.start[0]), float(line.start[1])),
            (float(line.end[0]), float(line.end[1]))]


def base(ax, ck):
    for poly in ck["opened"].values():
        x, y = poly.exterior.xy
        ax.fill(x, y, facecolor="white", edgecolor="#e6e6e6", linewidth=0.25, zorder=0)
    for poly in ck["occupied"].values():
        x, y = poly.exterior.xy
        ax.fill(x, y, facecolor="#9aa0a6", edgecolor="#5f6368", linewidth=0.35, zorder=1)
    ax.set_aspect("equal"); ax.axis("off")


def save(fig, stem):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        fig.savefig(OUT / f"{stem}.{ext}", dpi=200, bbox_inches="tight")
    print("wrote", stem)


def main():
    ck = build_checker()
    pool = ck["pool"]
    H = sorted(set(C.selected("29-H")[0]))
    ids28 = sorted(SEL28)

    # 29-H with 1054 highlighted
    fig = Figure(figsize=(10, 10), layout="constrained"); FigureCanvasAgg(fig)
    ax = fig.subplots(); base(ax, ck)
    others = [pool[i] for i in H if i != 1054]
    ax.add_collection(LineCollection([seg(l) for l in others], colors="#e02020", linewidths=1.4, zorder=3))
    ax.add_collection(LineCollection([seg(pool[1054])], colors="#0050ff", linewidths=3.0, zorder=4))
    ax.autoscale_view()
    ax.set_title("29-H: removed line 1054 (blue) — mean depth 3.64, betweenness 0")
    save(fig, "map-29H-removed-1054")

    # 28-line graph coloured by mean depth (lower = more integrated -> red end)
    g = line_graph([pool[i] for i in ids28])
    md = measures(g)
    # colour by -mean_depth so most integrated = high value = red
    vals = [-md[k] for k in g.nodes]
    scale = SyntaxScale(vals)
    fig = Figure(figsize=(10, 10), layout="constrained"); FigureCanvasAgg(fig)
    ax = fig.subplots(); base(ax, ck)
    coll = LineCollection([seg(pool[i]) for i in ids28], cmap=scale.cmap, norm=scale.norm,
                          linewidths=2.6, zorder=3)
    coll.set_array(masked_values(vals))
    ax.add_collection(coll)
    scale.colorbar(fig, ax, "Mean depth (low = integrated = warm)", shrink=0.75)
    ax.autoscale_view()
    ax.set_title("28-line axial graph coloured by mean depth")
    save(fig, "map-28-mean-depth")


if __name__ == "__main__":
    main()
