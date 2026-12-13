"""Six-terrain synthesis figures: compact lines, optimised depth, improvement, and
exact-vs-approximate region counts across the four new terrains."""
import json
import os
from pathlib import Path

ROOT = "/Users/ucft654/Developer/first-project/voronoi-app"
os.chdir(ROOT)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(ROOT) / "diagnostics/strict-generalisation/canonical-six-terrain-seed40-1"
FIG = BASE / "figures"; FIG.mkdir(exist_ok=True)
syn = json.loads((BASE / "synthesis.json").read_text())
order = ["flat-40", "hill-40", "ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]
names = {"flat-40": "Flat", "hill-40": "Hill", "ridge-40": "Ridge", "shoulder-40": "Shoulder",
         "converging_valleys-40": "Conv. Valleys", "twin_peaks-40": "Twin Peaks"}
labels = [names[t] for t in order if t in syn and syn[t].get("compact_lines") is not None]


def num(v):
    return None if v is None else float(v)


# compact lines
fig, ax = plt.subplots(figsize=(7, 4))
vals = [syn[t]["compact_lines"] for t in order if t in syn]
ax.bar(labels, vals, color="#2f6f95")
for i, v in enumerate(vals):
    ax.text(i, v + 0.3, str(v), ha="center", fontsize=8)
ax.set_ylabel("compact axial lines"); ax.set_title("Six-terrain seed-40 — canonical compact line count", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "six_terrain_compact_lines.png", dpi=140); plt.close(fig)

# optimised depth (only terrains with md_after)
have = [t for t in order if t in syn and syn[t].get("md_after") is not None]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar([names[t] for t in have], [syn[t]["md_after"] for t in have], color="#1d7a4a")
ax.set_ylabel("fixed-doorway mean depth (optimised)")
ax.set_title("Six-terrain seed-40 — optimised fixed-doorway topological mean depth", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "six_terrain_optimised_depth.png", dpi=140); plt.close(fig)

# before/after depth
fig, ax = plt.subplots(figsize=(7, 4))
import numpy as np
x = np.arange(len(have))
ax.bar(x - 0.2, [syn[t]["md_before"] for t in have], width=0.4, label="compact", color="#b62e47")
ax.bar(x + 0.2, [syn[t]["md_after"] for t in have], width=0.4, label="optimised", color="#1d7a4a")
ax.set_xticks(x); ax.set_xticklabels([names[t] for t in have])
ax.set_ylabel("mean depth"); ax.legend(fontsize=8)
ax.set_title("Topological mean depth: compact vs optimised (same cardinality)", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "six_terrain_depth_before_after.png", dpi=140); plt.close(fig)

# exact vs approximate region counts
approx = {"ridge-40": 255, "shoulder-40": 265, "converging_valleys-40": 205, "twin_peaks-40": 258}
new = ["ridge-40", "shoulder-40", "converging_valleys-40", "twin_peaks-40"]
x = np.arange(len(new))
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(x - 0.2, [approx[t] for t in new], width=0.4, label="approximate", color="#d9a441")
ax.bar(x + 0.2, [syn[t]["regions"] for t in new], width=0.4, label="exact proved_global", color="#2f6f95")
ax.set_xticks(x); ax.set_xticklabels([names[t] for t in new]); ax.set_ylabel("region count"); ax.legend(fontsize=8)
ax.set_title("Approximate vs exact maximal convex-space counts", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "six_terrain_region_counts.png", dpi=140); plt.close(fig)
print("synthesis figures written")
