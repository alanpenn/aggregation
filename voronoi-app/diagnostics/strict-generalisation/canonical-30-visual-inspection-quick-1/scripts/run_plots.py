"""Render the 30-case visual inspection atlas from the saved Phase II final maps.

Per-case figures, per-terrain 5-panel contact sheets, and a 30-panel atlas. Uses only the saved
final selection/certificate (plot_geometry loads geometry; no optimisation rerun).
"""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
HERE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-30-visual-inspection-quick-1"
sys.path.insert(0, str(HERE / "scripts"))

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt

import plot_geometry as G

FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)
TERRAINS = G.TERRAINS
SEEDS = G.SEEDS
TL = G.TERRAIN_LABEL


def verify_status():
    p = HERE / "visual-inspection-verification.json"
    if not p.exists():
        return {}
    return json.load(open(p))


def render_case(geom, path):
    fig, ax = plt.subplots(figsize=(7, 7.6))
    G.render(geom, ax, title=True, fontscale=1.0)
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    if str(path).endswith(".png"):
        fig.savefig(str(path)[:-4] + ".svg", facecolor="white")
    plt.close(fig)


def render_case_ax(geom, ax, fontscale=0.62):
    G.render(geom, ax, title=True, fontscale=fontscale)


def main():
    ver = verify_status()
    print("verification entries:", len(ver))

    # 1) per-case
    index_rows = []
    geoms = {}
    for t in TERRAINS:
        for s in SEEDS:
            key = f"{t}-{s}"
            geom = G.load_case_geometry(t, s)
            geoms[key] = geom
            p = FIG / f"{key}-final-map.png"
            render_case(geom, p)
            index_rows.append({
                "terrain": t, "seed": s,
                "final_line_count": geom["final_cardinality"],
                "final_doorway_mean_depth": geom["final_md_doorway"],
                "figure_filename": f"figures/{key}-final-map.png",
                "replay_ok": ver.get(key, {}).get("replay_ok"),
            })
            print(f"[per-case] {key} -> {p.name}", flush=True)

    with open(HERE / "visual-inspection-index.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(index_rows[0].keys()))
        w.writeheader()
        w.writerows(index_rows)

    # 2) per-terrain contact sheets (5 panels)
    for t in TERRAINS:
        fig, axes = plt.subplots(1, 5, figsize=(40, 8.4))
        for ax, s in zip(axes, SEEDS):
            render_case_ax(geoms[f"{t}-{s}"], ax)
        fig.suptitle(f"{TL[t]} — final lexicographic maps across 5 seeds", x=0.01, ha="left", fontsize=16)
        fig.tight_layout(rect=[0, 0, 1, 0.96])
        fig.savefig(FIG / f"contact-{t}.png", dpi=140, facecolor="white")
        plt.close(fig)
        print(f"[contact] contact-{t}.png", flush=True)

    # 3) full 30-panel atlas, grouped by terrain, ordered by seed
    fig, axes = plt.subplots(len(TERRAINS), len(SEEDS), figsize=(48, 58))
    for ti, t in enumerate(TERRAINS):
        for si, s in enumerate(SEEDS):
            render_case_ax(geoms[f"{t}-{s}"], axes[ti][si], fontscale=0.7)
    fig.suptitle("Canonical 30-case — final lexicographic minimal axial maps (grouped by terrain, ordered by seed)",
                 x=0.01, ha="left", fontsize=22)
    fig.tight_layout(rect=[0, 0, 1, 0.99])
    fig.savefig(FIG / "contact-all-30.png", dpi=110, facecolor="white")
    plt.close(fig)
    print("[atlas] contact-all-30.png", flush=True)


if __name__ == "__main__":
    main()
