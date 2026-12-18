# Complete-extent 30-case visual inspection atlas

Rendering-only regeneration of the 30 final lexicographically optimised canonical axial maps,
drawn so that **every selected axial line is shown in full and every selected-line intersection
lies inside the plotting area** with a ≥5% margin.

- Source results: `canonical-30-lexicographic-reoptimisation-1/results/` (unchanged).
- No settlement, convex region, candidate pool, selection or F1–F5 was regenerated.
- No candidate IDs or line reference numbers are labelled; building numbers (original IDs) are.

## What changed vs the previous atlas
The previous atlas set the plot extent to the building bbox + 2 only, clipping axial lines that
run to the domain boundary (118 selected-line intersections in 22/30 cases were outside the old
frame, including Hill 40 1490 × 207). This atlas uses the union of the building bbox and the full
selected-segment bbox plus a ≥5% margin, equal aspect.

## Outputs
- `figures/<terrain>-<seed>-final-map.png` and `.svg` — 30 individual high-resolution maps
  (SVG building numbers are editable `<text>`).
- `figures/contact-flat.png`, `contact-hill.png`, `contact-ridge.png`, `contact-shoulder.png`,
  `contact-converging_valleys.png`, `contact-twin_peaks.png` — six 5-seed terrain contact sheets.
- `figures/contact-all-30.png` and `contact-all-30.svg` — 30-panel atlas, 6 terrain rows × 5 seed
  columns.
- `rendering-verification.json`, `report.md`, `scripts/`.

## Verify
`.venv/bin/python diagnostics/strict-generalisation/canonical-30-visual-inspection-complete-extent-1/scripts/run_atlas.py`
reproduces the atlas and verification (read-only; no optimisation).
