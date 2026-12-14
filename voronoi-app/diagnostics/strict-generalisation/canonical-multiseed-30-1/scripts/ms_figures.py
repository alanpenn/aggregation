"""Multi-seed synthesis figures (terrain x seed matrices) + per-case cover/map figures.
Reads only completed cases; skips incomplete ones."""
import json
import os
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-multiseed-30-1"
FIG = BASE / "figures"; FIG.mkdir(exist_ok=True)
TERRAINS = ["flat", "hill", "ridge", "shoulder", "converging_valleys", "twin_peaks"]
SEEDS = [7, 42, 101, 202]


def load_synth():
    p = BASE / "synthesis.json"
    return json.loads(p.read_text())["rows"] if p.exists() else {}


def matrix(rows, key):
    M = np.full((len(TERRAINS), len(SEEDS)), np.nan)
    for i, t in enumerate(TERRAINS):
        for j, s in enumerate(SEEDS):
            r = rows.get(f"{t}-{s}")
            if r and r.get(key) is not None:
                M[i, j] = float(r[key])
    return M


def heatmap(rows, key, title, fname, cmap, fmt="%.0f"):
    M = matrix(rows, key)
    fig, ax = plt.subplots(figsize=(6, 4))
    im = ax.imshow(M, cmap=cmap, aspect="auto")
    ax.set_xticks(range(len(SEEDS))); ax.set_xticklabels([str(s) for s in SEEDS])
    ax.set_yticks(range(len(TERRAINS))); ax.set_yticklabels([t.replace("_", " ") for t in TERRAINS])
    ax.set_xlabel("seed"); ax.set_title(title, loc="left", fontsize=9)
    for i in range(len(TERRAINS)):
        for j in range(len(SEEDS)):
            if not np.isnan(M[i, j]):
                ax.text(j, i, fmt % M[i, j], ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout(); fig.savefig(FIG / fname, dpi=140); plt.close(fig)


def main():
    rows = load_synth()
    if not rows:
        print("no synthesis yet"); return
    heatmap(rows, "regions", "Exact maximal convex regions (terrain x seed)", "matrix_regions.png", "Blues")
    heatmap(rows, "lines", "Compact canonical line count (terrain x seed)", "matrix_lines.png", "Oranges")
    heatmap(rows, "md_after", "Optimised fixed-doorway mean depth (terrain x seed)", "matrix_md.png", "Greens", "%.3f")
    heatmap(rows, "improvement_pct", "Topological improvement % (terrain x seed)", "matrix_improvement.png", "Purples", "%.1f")
    # lines vs rank scatter
    fig, ax = plt.subplots(figsize=(6, 4))
    for t in TERRAINS:
        xs = [rows[f"{t}-{s}"]["rank"] for s in SEEDS if f"{t}-{s}" in rows]
        ys = [rows[f"{t}-{s}"]["lines"] for s in SEEDS if f"{t}-{s}" in rows]
        if xs:
            ax.scatter(xs, ys, label=t.replace("_", " "), s=28)
    ax.set_xlabel("required winding rank"); ax.set_ylabel("compact lines")
    ax.set_title("Compact lines vs required circulation rank", loc="left", fontsize=9)
    ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "lines_vs_rank.png", dpi=140); plt.close(fig)
    print("figures written:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
