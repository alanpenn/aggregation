# Quick visual inspection atlas — final 30-case lexicographic minimal axial maps

First-pass inspection set for the 30 canonical configurations using the **saved final maps**
from the Phase II lexicographic reoptimisation
(`canonical-30-lexicographic-reoptimisation-1/results/<terrain>-<seed>.json`).

- No optimisation was rerun.
- Each saved final map was reloaded and independently re-certified (F1–F5, winding rank,
  doorway mean depth, 4,950/4,950 pairs reachable) before plotting; all 30 replay correctly
  (`visual-inspection-verification.json`).
- Building numbers are shown on every figure. No axial line IDs / candidate numbers are drawn.

## Contents
- `figures/<terrain>-<seed>-final-map.png` (and `.svg`) — 30 per-case maps.
- `figures/contact-<terrain>.png` — 5-panel sheet per terrain (seeds 7, 40, 42, 101, 202).
- `figures/contact-all-30.png` — 30-panel atlas, grouped by terrain, ordered by seed.
- `visual-inspection-index.csv` — terrain, seed, final line count, final doorway mean depth,
  figure filename, replay_ok.
- `visual-inspection-verification.json` — re-certification detail for all 30 cases.
- `scripts/` — `plot_geometry.py`, `rebuild_problem.py`, `verify_cases.py`, `run_plots.py`.

## Reading the figures
- Grey shapes: building footprints, numbered 1–100.
- Light blue outlines: exact maximal convex regions (from the frozen exact cover).
- Red lines: final selected axial lines.
- Title: terrain, seed, final line count, required winding rank, final doorway mean depth.
