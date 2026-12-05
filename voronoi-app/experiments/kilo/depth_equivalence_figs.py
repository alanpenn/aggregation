"""Diagrams for the depth-equivalence experiment."""
import json
import matplotlib
matplotlib.use("Agg")
from fractions import Fraction
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection

from experiments.kilo.landscape_ctx import Context, SEL28, EXP

D = EXP.parent / "axial-depth-equivalence-1"
INV = EXP.parent / "axial-configurational-invariance-1"


def seg(ctx, i):
    l = ctx.pool[i]
    return [(float(l.start[0]), float(l.start[1])), (float(l.end[0]), float(l.end[1]))]


def panel(ax, ctx):
    for poly in ctx.ck["occupied"].values():
        x, y = poly.exterior.xy
        ax.fill(x, y, facecolor="#dddddd", edgecolor="#bbbbbb", linewidth=0.3, zorder=0)
    ax.set_aspect("equal"); ax.axis("off")


def save(fig, stem):
    for ext in ("svg", "png"):
        fig.savefig(D / f"{stem}.{ext}", dpi=200, bbox_inches="tight")
    print("wrote", stem)


def main():
    ctx = Context()
    ex = json.load(open(D / "exchange-examples.json"))
    base = sorted(SEL28)

    def draw_pair(stem, member, title):
        if member is None:
            return
        m_ids = json.load(open(INV / "axial-graph-measures.json"))
        key = member["key"]
        mid = m_ids[key]["ids"]
        rem = sorted(set(base) - set(mid)); add = sorted(set(mid) - set(base))
        fig = Figure(figsize=(18, 9), layout="constrained"); FigureCanvasAgg(fig)
        ax1, ax2 = fig.subplots(1, 2)
        panel(ax1, ctx); panel(ax2, ctx)
        ax1.add_collection(LineCollection([seg(ctx, i) for i in base], colors="#cccccc", linewidths=1.0, zorder=2))
        ax1.add_collection(LineCollection([seg(ctx, i) for i in rem], colors="#0050ff", linewidths=3.0, zorder=3))
        ax2.add_collection(LineCollection([seg(ctx, i) for i in mid], colors="#cccccc", linewidths=1.0, zorder=2))
        ax2.add_collection(LineCollection([seg(ctx, i) for i in add], colors="#00a000", linewidths=3.0, zorder=3))
        ax1.set_title(f"base: removed (blue) {rem}"); ax2.set_title(f"alternative: added (green) {add}")
        fig.suptitle(title)
        save(fig, stem)

    draw_pair("fig-01-depth-preserving-iso", ex.get("A_iso_same_depth"),
              "A. Depth-preserving exchange (isomorphic graph, identical 100x100 matrix)")
    draw_pair("fig-02-depth-preserving-noniso", ex.get("B_noniso_same_depth"),
              "B. Depth-preserving exchange (NON-isomorphic graph, identical matrix)")
    draw_pair("fig-03-depth-preserving-changed-doors", ex.get("C_changed_visible_same_depth"),
              "C. Depth-preserving with changed door-visible sets")
    # fig-04: choice divergence within identical-depth class -> bar of max_choice across class
    meas = json.load(open(INV / "axial-graph-measures.json"))
    door = json.load(open(INV / "doorway-depth-matrices.json"))
    keys = list(meas); basek = next(k for k in keys if meas[k]["is_base"])
    mats = {}
    for k in keys:
        mats.setdefault(tuple(tuple(r) for r in door[k]), []).append(k)
    big = max(mats.values(), key=len)
    mc = [meas[k]["max_choice_norm"] for k in big]
    fig = Figure(figsize=(9, 5), layout="constrained"); FigureCanvasAgg(fig); ax = fig.subplots()
    ax.hist(mc, bins=30, color="#e06020")
    ax.set_xlabel("peak (max) axial choice"); ax.set_ylabel("number of maps")
    ax.set_title("Identical doorway-depth matrix, different peak choice (same 122-map class)")
    save(fig, "fig-04-choice-divergence-identical-depth")
    print("diagrams done")


if __name__ == "__main__":
    main()
