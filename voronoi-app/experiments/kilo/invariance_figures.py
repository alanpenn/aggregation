"""Figures for the axial configurational-invariance experiment."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection

from experiments.kilo.landscape_ctx import Context, SEL28, EXP

OUT = EXP.parent / "axial-configurational-invariance-1"
FIG = OUT / "figures"


def save(fig, stem):
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        fig.savefig(FIG / f"{stem}.{ext}", dpi=200, bbox_inches="tight")
    print("wrote", stem)


def main():
    ctx = Context()
    meas = json.load(open(OUT / "axial-graph-measures.json"))
    door = json.load(open(OUT / "doorway-depth-matrices.json"))
    keys = list(meas)
    base = next(k for k in keys if meas[k]["is_base"])

    # 1. distribution of fixed-doorway mean depth
    dm = [np.mean([door[k][i][j] for i in range(100) for j in range(100) if i != j]) for k in keys]
    fig = Figure(figsize=(8, 5), layout="constrained"); FigureCanvasAgg(fig); ax = fig.subplots()
    ax.hist(dm, bins=40, color="#2659a0")
    ax.axvline(dm[keys.index(base)], color="#e02020", label="base 28")
    ax.set_xlabel("fixed-doorway mean axial depth"); ax.set_ylabel("number of maps (of 380)")
    ax.set_title("Distribution of fixed-doorway mean depth across 380 certified 28-line maps"); ax.legend()
    save(fig, "fig-01-doorway-mean-depth-distribution")

    # 2. distribution of global axial mean depth
    gmd = [meas[k]["global_md"] for k in keys]
    fig = Figure(figsize=(8, 5), layout="constrained"); FigureCanvasAgg(fig); ax = fig.subplots()
    ax.hist(gmd, bins=40, color="#5a8f3a")
    ax.axvline(meas[base]["global_md"], color="#e02020", label="base 28")
    ax.set_xlabel("conventional global axial mean depth"); ax.set_ylabel("number of maps (of 380)")
    ax.set_title("Distribution of conventional axial mean depth across 380 maps"); ax.legend()
    save(fig, "fig-02-global-md-distribution")

    # 3. scatter geometric difference vs doorway-matrix difference
    gc = json.load(open(OUT / "geometric-configurational-comparison.json"))["per_map"]
    xs = [r["symdiff"] for r in gc]; ys = [r["mean_abs_door_diff"] for r in gc]
    fig = Figure(figsize=(8, 5), layout="constrained"); FigureCanvasAgg(fig); ax = fig.subplots()
    ax.scatter(xs, ys, s=14, c="#2659a0", alpha=0.6)
    ax.set_xlabel("candidate symmetric difference from base (2 = 1-for-1, 4 = 2-for-2)")
    ax.set_ylabel("mean absolute doorway-depth difference")
    ax.set_title("Geometric difference vs configurational difference (weak; many zero)")
    save(fig, "fig-03-geometry-vs-config-difference")

    # 4. spatial map of per-doorway variability
    pv = json.load(open(OUT / "per-doorway-variability.json"))
    stds = np.array(pv["per_door_mean_depth_std"])
    # door points
    from voronoi_app.experimental_visibility import IndexedClearance
    from voronoi_app.strict_generalisation import extract_doors
    from voronoi_app.angular import LineClearance
    idx = IndexedClearance(LineClearance(ctx.ck["accessible"], ctx.ck["B"], original_obstacles=ctx.ck["occupied"].values()))
    doors, _ = extract_doors(ctx.ck["inputs"], idx, set(ctx.ck["opened"]), ctx.ck["polygons"])
    from fractions import Fraction
    xs = [float(Fraction(d["point"][0])) for d in doors]; ys = [float(Fraction(d["point"][1])) for d in doors]
    fig = Figure(figsize=(9, 9), layout="constrained"); FigureCanvasAgg(fig); ax = fig.subplots()
    for poly in ctx.ck["occupied"].values():
        x, y = poly.exterior.xy; ax.fill(x, y, facecolor="#dddddd", edgecolor="#bbbbbb", linewidth=0.3, zorder=0)
    sc = ax.scatter(xs, ys, c=stds, cmap="inferno", s=80, edgecolor="black", linewidth=0.3, zorder=3)
    fig.colorbar(sc, ax=ax, label="per-doorway mean-depth std across 380 maps", shrink=0.75)
    ax.set_aspect("equal"); ax.set_title("Spatial concentration of doorway accessibility variation")
    save(fig, "fig-04-doorway-variability-map")

    # 5. two configurally equivalent maps (identical doorway matrix, different ids)
    mats = {}
    for k in keys:
        mats.setdefault(tuple(tuple(r) for r in door[k]), []).append(k)
    equiv = [g for g in mats.values() if len(g) > 1]
    if equiv:
        g = max(equiv, key=len)
        a, b = g[0], g[1]
        fig = Figure(figsize=(18, 9), layout="constrained"); FigureCanvasAgg(fig)
        ax1, ax2 = fig.subplots(1, 2)
        for ax, k, title in ((ax1, a, "map A"), (ax2, b, "map B (identical doorway depth matrix)")):
            for poly in ctx.ck["occupied"].values():
                x, y = poly.exterior.xy; ax.fill(x, y, facecolor="#dddddd", edgecolor="#bbbbbb", linewidth=0.3, zorder=0)
            ax.add_collection(LineCollection([[(float(ctx.pool[i].start[0]), float(ctx.pool[i].start[1])),
                                               (float(ctx.pool[i].end[0]), float(ctx.pool[i].end[1]))] for i in meas[k]["ids"]],
                                             colors="#e02020", linewidths=1.4, zorder=3))
            ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title)
        fig.suptitle("Configurationally equivalent maps (same 100x100 doorway depth matrix)")
        save(fig, "fig-05-equivalent-maps")

    # 6. most divergent maps: max doorway-mean vs min
    order = sorted(range(len(keys)), key=lambda i: dm[i])
    lo, hi = keys[order[0]], keys[order[-1]]
    fig = Figure(figsize=(18, 9), layout="constrained"); FigureCanvasAgg(fig)
    ax1, ax2 = fig.subplots(1, 2)
    for ax, k, title in ((ax1, hi, "deepest doorway mean"), (ax2, lo, "shallowest doorway mean")):
        for poly in ctx.ck["occupied"].values():
            x, y = poly.exterior.xy; ax.fill(x, y, facecolor="#dddddd", edgecolor="#bbbbbb", linewidth=0.3, zorder=0)
        ax.add_collection(LineCollection([[(float(ctx.pool[i].start[0]), float(ctx.pool[i].start[1])),
                                           (float(ctx.pool[i].end[0]), float(ctx.pool[i].end[1]))] for i in meas[k]["ids"]],
                                         colors="#2659a0", linewidths=1.4, zorder=3))
        ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title + f" ({np.mean([door[k][i][j] for i in range(100) for j in range(100) if i!=j]):.3f})")
    fig.suptitle("Most configurational-range extreme maps")
    save(fig, "fig-06-extremes")

    print("figures done")


if __name__ == "__main__":
    main()
