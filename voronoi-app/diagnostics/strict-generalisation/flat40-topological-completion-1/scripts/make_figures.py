"""Flat 40 completion figures (original settlement geometry, identical extents)."""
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

import experiments.kilo._common as C

OUT = Path(ROOT) / "diagnostics/strict-generalisation/flat40-topological-completion-1"
FIG = OUT / "figures"; FIG.mkdir(parents=True, exist_ok=True)
REF28 = [293, 364, 420, 492, 510, 595, 640, 714, 764, 781, 824, 844, 866, 979, 991, 1064,
         1080, 1137, 1195, 1226, 1244, 1257, 1278, 1369, 1410, 1435, 1470, 1532]


def load():
    inputs = C.load_inputs()
    pool = C.load_lines().candidates
    reg = json.load(open("research/flat40/maximal-regions.json"))["regions"]
    from shapely import from_wkb
    polys = {int(k): from_wkb(w) for k, w in inputs["settlement"]["polygons_wkb"].items()}
    xs = [x for p in polys.values() for x in (p.bounds[0], p.bounds[2])]
    ys = [y for p in polys.values() for y in (p.bounds[1], p.bounds[3])]
    ext = (min(xs), min(ys), max(xs), max(ys))
    return polys, pool, reg, ext


def frame(ax, polys, ext, title):
    ax.set(xlim=(ext[0], ext[2]), ylim=(ext[1], ext[3]), aspect="equal")
    ax.set_title(title, loc="left", fontsize=8); ax.set_axis_off()
    ax.add_collection(PolyCollection([list(p.exterior.coords) for p in polys.values()],
                                     facecolors="#e9e4dc", edgecolors="#b7ab9b", linewidths=0.25, zorder=1))


def regions(ax, reg):
    shapes = [[(float(Fraction(a)), float(Fraction(b))) for a, b in r["vertices"]] for r in reg.values()]
    ax.add_collection(PolyCollection(shapes, facecolors="#7fb2d6", edgecolors="#2f6f95",
                                     linewidths=0.2, alpha=0.28, zorder=2))


def lines(ax, pool, ids, color, w=0.9, z=4):
    segs = [(tuple(map(float, pool[i].start)), tuple(map(float, pool[i].end))) for i in ids]
    ax.add_collection(LineCollection(segs, colors=color, linewidths=w, zorder=z))


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, dpi=140); plt.close(fig)


def main():
    polys, pool, reg, ext = load()
    base = json.loads((OUT / "baseline-topology.json").read_text())
    opt = json.loads((OUT / "optimised-selection.json").read_text())
    selH, selO = base["selection"], opt["selection"]

    fig, ax = plt.subplots(figsize=(7, 7)); frame(ax, polys, ext, f"Flat 40 — historical canonical 28-line map (md={base['topology']['md_doorway']:.4f})")
    regions(ax, reg); lines(ax, pool, selH, "#b62e47"); save(fig, "01_historical_28_line_map.png")

    fig, ax = plt.subplots(figsize=(7, 7)); frame(ax, polys, ext, f"Flat 40 — optimised 28-line map (md={opt['topology']['md_doorway']:.4f})")
    regions(ax, reg); lines(ax, pool, selO, "#1d7a4a"); save(fig, "02_optimised_28_line_map.png")

    keep = set(selH) & set(selO); out = set(selH) - set(selO); inn = set(selO) - set(selH)
    fig, ax = plt.subplots(figsize=(7, 7)); frame(ax, polys, ext, "Flat 40 — replaced lines (removed=red, added=green, kept=grey)")
    lines(ax, pool, sorted(keep), "#888888", 0.7, 3)
    lines(ax, pool, sorted(out), "#b62e47", 1.4, 5)
    lines(ax, pool, sorted(inn), "#1d7a4a", 1.4, 6)
    save(fig, "03_replaced_lines_overlay.png")

    dh = {int(k): v for k, v in base["topology"]["doorway_pair_distribution"].items()}
    do = {int(k): v for k, v in opt["topology"]["doorway_pair_distribution"].items()}
    labels = sorted(set(dh) | set(do)); xs = range(len(labels))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar([x - 0.2 for x in xs], [dh.get(k, 0) for k in labels], width=0.4, label=f"historical (md={base['topology']['md_doorway']:.3f})")
    ax.bar([x + 0.2 for x in xs], [do.get(k, 0) for k in labels], width=0.4, label=f"optimised (md={opt['topology']['md_doorway']:.3f})")
    ax.set_xticks(list(xs)); ax.set_xticklabels(labels)
    ax.set_xlabel("doorway-pair line-change depth"); ax.set_ylabel("pair count")
    ax.set_title("Flat 40 — fixed-doorway topological depth distribution (4,950 pairs)", loc="left", fontsize=8)
    ax.legend(fontsize=8); save(fig, "04_doorway_depth_distribution.png")

    imp = json.loads((OUT / "improvement.json").read_text())
    acc = imp["accepted_exchanges"]
    steps = list(range(len(acc) + 1))
    vals = [base["topology"]["md_doorway"]] + [e["md"] for e in acc]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(steps, vals, marker="o", color="#2f6f95")
    ax.set_xlabel("accepted exchange"); ax.set_ylabel("fixed-doorway mean depth")
    ax.set_title("Flat 40 — mean depth improvement by accepted exchange", loc="left", fontsize=8)
    save(fig, "05_improvement_by_exchange.png")

    fig, ax = plt.subplots(figsize=(5, 4))
    x = [0, 1]
    ax.bar([i - 0.2 for i in x], [base["topology"]["md_doorway"], opt["topology"]["md_doorway"]], width=0.4, label="fixed-doorway MD")
    ax.bar([i + 0.2 for i in x], [base["topology"]["md_internal"], opt["topology"]["md_internal"]], width=0.4, label="internal axial MD")
    ax.set_xticks(x); ax.set_xticklabels(["historical", "optimised"]); ax.set_ylabel("mean depth")
    ax.set_title("Flat 40 — fixed-doorway vs internal axial mean depth", loc="left", fontsize=8)
    ax.legend(fontsize=8); save(fig, "06_conventional_vs_doorway_md.png")
    print("figures:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
