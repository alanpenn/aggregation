"""Side-by-side visual comparison: canonical 31-line vs certified 28-line Flat 40 axial maps.

Read-only. Uses saved selections + exact geometry; no regeneration/optimisation.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon as MplPolygon

from experiments.kilo.canonical_core import canonical_problem_corrected_flat40
from experiments.kilo import _common as C

OUT = "diagnostics/strict-generalisation/axial-31-vs-28-visual-comparison-1"
FIG = OUT + "/figures"
B31 = sorted(json.load(open("diagnostics/strict-generalisation/axial-canonical-algorithm-1/flat40-benchmark.json"))["selection"])
C28 = sorted(json.load(open("diagnostics/strict-generalisation/convex-nerve-1/stageC/certificate-28.json"))["selection"])
SHARED = sorted(set(B31) & set(C28)); ONLY31 = sorted(set(B31) - set(C28)); ONLY28 = sorted(set(C28) - set(B31))

P = canonical_problem_corrected_flat40()
OCC = P["occupied"]; OPEN = P["opened"]; POOL = P["pool"].candidates
EXT = (0, 0, 100, 100)  # fixed extent, no auto-rescale


def seg(i):
    l = POOL[i]
    return [(float(l.start[0]), float(l.start[1])), (float(l.end[0]), float(l.end[1]))]


def panel(ax, title, subtitle, ids_ids, colors_per_id=None, lw=1.5, label_ids=()):
    ax.set_xlim(EXT[0], EXT[2]); ax.set_ylim(EXT[1], EXT[3]); ax.set_aspect("equal")
    # accessible background
    ax.add_patch(MplPolygon([(EXT[0], EXT[1]), (EXT[2], EXT[1]), (EXT[2], EXT[3]), (EXT[0], EXT[3])],
                            closed=True, facecolor="#f4f2ee", edgecolor="none", zorder=0))
    for poly in OPEN.values():
        x, y = poly.exterior.xy
        ax.add_patch(MplPolygon(np.column_stack([x, y]), closed=True, facecolor="#ffffff",
                                edgecolor="#e2e2e2", linewidth=0.3, zorder=0.5))
    for poly in OCC.values():
        x, y = poly.exterior.xy
        ax.add_patch(MplPolygon(np.column_stack([x, y]), closed=True, facecolor="#9aa0a6",
                                edgecolor="#5f6368", linewidth=0.4, zorder=1))
    # settlement boundary
    ax.add_patch(MplPolygon([(EXT[0], EXT[1]), (EXT[2], EXT[1]), (EXT[2], EXT[3]), (EXT[0], EXT[3])],
                            closed=True, facecolor="none", edgecolor="#333333", linewidth=0.8, zorder=2))
    # lines grouped by colour
    groups = {}
    for i in ids_ids:
        col = colors_per_id(i) if colors_per_id else "#e02020"
        groups.setdefault(col, []).append(i)
    for col, idlist in groups.items():
        ax.add_collection(LineCollection([seg(i) for i in idlist], colors=col, linewidths=lw, zorder=3))
    # labels for chosen ids
    for i in label_ids:
        l = POOL[i]; mx = (float(l.start[0]) + float(l.end[0])) / 2; my = (float(l.start[1]) + float(l.end[1])) / 2
        ax.text(mx, my, str(i), fontsize=5.5, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75), zorder=4)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8)
    ax.set_title(title, fontsize=13, pad=6)
    ax.text(0.5, -0.04, subtitle, fontsize=9, ha="center", va="top", transform=ax.transAxes, color="#444")


def save(fig, stem):
    for e in ("svg", "png"):
        fig.savefig(f"{FIG}/{stem}.{e}", dpi=200, bbox_inches="tight")
    print("wrote", stem)


def fig1():
    fig = Figure(figsize=(20, 10.5), layout="constrained"); FigureCanvasAgg(fig)
    ax1, ax2 = fig.subplots(1, 2)
    panel(ax1, "Canonical 31-line map  —  axial-canonical-1.0.0", "31 selected axial lines", B31)
    panel(ax2, "Certified 28-line map  —  strict-generalisation", "28 selected axial lines", C28)
    fig.suptitle("Flat 40 axial maps — identical geometry, extent and style", fontsize=15)
    save(fig, "fig-01-side-by-side")


def fig2():
    color = lambda i: ("#265990" if i in SHARED else "#e08a1e" if i in ONLY31 else "#2f8f2f")
    fig = Figure(figsize=(20, 10.5), layout="constrained"); FigureCanvasAgg(fig)
    ax1, ax2 = fig.subplots(1, 2)
    # left shows 31-map lines; right shows 28-map lines; shared in blue in both
    panel(ax1, "31-line map", f"shared {len(SHARED)} (blue) · 31-only {len(ONLY31)} (orange)",
          B31, color, label_ids=[i for i in B31 if i not in SHARED])
    panel(ax2, "28-line map", f"shared {len(SHARED)} (blue) · 28-only {len(ONLY28)} (green)",
          C28, color, label_ids=[i for i in C28 if i not in SHARED])
    from matplotlib.lines import Line2D
    leg = [Line2D([0], [0], color="#265990", lw=2, label="shared"),
           Line2D([0], [0], color="#e08a1e", lw=2, label="31-only"),
           Line2D([0], [0], color="#2f8f2f", lw=2, label="28-only")]
    fig.legend(handles=leg, loc="lower center", ncol=3, frameon=False)
    fig.suptitle("Candidate-level differences (identical extent)", fontsize=15)
    save(fig, "fig-02-candidate-differences")


def fig3():
    fig = Figure(figsize=(11, 11), layout="constrained"); FigureCanvasAgg(fig)
    ax = fig.subplots()
    panel(ax, "Combined overlay: 31-line (orange) vs 28-line (green); shared (blue)",
          "both selections drawn on identical geometry", [], lw=1.3)
    for col, idlist in (("#265990", SHARED), ("#e08a1e", ONLY31), ("#2f8f2f", ONLY28)):
        ax.add_collection(LineCollection([seg(i) for i in idlist], colors=col, linewidths=1.6, zorder=3))
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([0], [0], color="#265990", lw=2, label=f"shared ({len(SHARED)})"),
                       Line2D([0], [0], color="#e08a1e", lw=2, label=f"31-only ({len(ONLY31)})"),
                       Line2D([0], [0], color="#2f8f2f", lw=2, label=f"28-only ({len(ONLY28)})")],
              loc="upper right", fontsize=9)
    save(fig, "fig-03-combined-overlay")


def fig4():
    # pick up to 4 neighbourhoods with most differing lines: cluster differing-line midpoints
    diff_ids = ONLY31 + ONLY28
    pts = []
    for i in diff_ids:
        l = POOL[i]; pts.append(((float(l.start[0]) + float(l.end[0])) / 2, (float(l.start[1]) + float(l.end[1])) / 2, i))
    # simple grid clustering into 2x2 quadrants by median split, choose up to 4 densest cells
    from collections import defaultdict
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts])
    mx, my = np.median(xs), np.median(ys)
    cells = defaultdict(list)
    for (x, y, i) in pts:
        cells[(0 if x < mx else 1, 0 if y < my else 1)].append((x, y, i))
    # also add centroids of dense cells; choose top 4 cells by count, but ensure spatial spread
    chosen = sorted(cells.items(), key=lambda kv: -len(kv[1]))[:4]
    fig = Figure(figsize=(20, 16), layout="constrained"); FigureCanvasAgg(fig)
    axes = fig.subplots(2, 2)
    for ax, ((cx, cy), items) in zip(axes.flat, chosen):
        xs2 = [p[0] for p in items]; ys2 = [p[1] for p in items]
        # local window ~ +/-18 around centroid
        cx0 = np.mean(xs2); cy0 = np.mean(ys2); w = 20
        lo_x, hi_x = max(0, cx0 - w), min(100, cx0 + w); lo_y, hi_y = max(0, cy0 - w), min(100, cy0 + w)
        # draw buildings clipped
        for poly in OCC.values():
            x, y = poly.exterior.xy
            ax.add_patch(MplPolygon(np.column_stack([x, y]), closed=True, facecolor="#9aa0a6", edgecolor="#5f6368", linewidth=0.4, zorder=1))
        for col, idlist in (("#265990", SHARED), ("#e08a1e", ONLY31), ("#2f8f2f", ONLY28)):
            sub = [i for i in idlist if lo_x - 25 <= (float(POOL[i].start[0]) + float(POOL[i].end[0])) / 2 <= hi_x + 25
                   and lo_y - 25 <= (float(POOL[i].start[1]) + float(POOL[i].end[1])) / 2 <= hi_y + 25]
            ax.add_collection(LineCollection([seg(i) for i in sub], colors=col, linewidths=1.8, zorder=3))
            for i in sub:
                if i in diff_ids:
                    l = POOL[i]; xm = (float(l.start[0]) + float(l.end[0])) / 2; ym = (float(l.start[1]) + float(l.end[1])) / 2
                    ax.text(xm, ym, str(i), fontsize=7, ha="center", va="center",
                            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8), zorder=5)
        ax.set_xlim(lo_x, hi_x); ax.set_ylim(lo_y, hi_y); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f"Neighbourhood ({lo_x:.0f}-{hi_x:.0f}, {lo_y:.0f}-{hi_y:.0f})", fontsize=11)
    fig.suptitle("Local difference neighbourhoods (blue shared · orange 31-only · green 28-only)", fontsize=14)
    save(fig, "fig-04-local-differences")


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    fig1(); fig2(); fig3(); fig4()
    print("all figures done")
