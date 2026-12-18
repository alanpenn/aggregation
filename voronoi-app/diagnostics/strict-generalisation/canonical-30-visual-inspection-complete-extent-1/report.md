# Report — complete-extent 30-case visual inspection atlas

Rendering-only task. The final selected axial maps were NOT recomputed, modified or extended.
The saved final selections from `canonical-30-lexicographic-reoptimisation-1/results/` were drawn
with exact stored endpoints and exact maximal convex regions; no settlement, convex region,
candidate pool, selection or F1–F5 certificate was regenerated.

## Why the extents changed

The previous atlas (`canonical-30-visual-inspection-quick-1`) set the plotting extent to the
**building footprint bbox + 2 units only**, so selected axial lines that run to the settlement
domain boundary were cut off at the frame. Across the 30 maps, **118 selected-line intersections
in 22 of 30 cases fell outside that old frame** — including Hill 40 candidates 1490 × 207 at
(96.4885, 11.7854), which had clearance −3.81 (i.e. 3.81 units outside the old frame).

The revised extent is the **union of the building bbox and the full selected-segment bbox**, plus a
margin of **5% of the larger map dimension** on every side, with equal aspect. All selected segments
and all intersections now lie inside the frame with ≥ 5 data-unit clearance.

## Summary numbers

- Maps rendered: **30**.
- Selected lines per map: min 10, max 35, total 698.
- Exact selected-line intersections per map: min 17, max 85, total 1498.
- Minimum clearance (any intersection to the revised plot boundary): **5.000** data units.
- Intersections clipped by the revised extent: **0**. Segments/endpoints clipped: **0**.
- Intersections that were clipped by the old extent: 118 (across 22 cases).
- Rendering verification: **ALL PASS**.
- All 30: same selected candidate IDs as the saved result, same line count, identical exact endpoint
  coordinates, no segment omitted, no artificial extension, all intersections inside extent, all
  building footprints shown, all original building numbers preserved.

## Hill 40 candidate 1490 × 207

- candidate 1490: start [85.90503834921677, 82.19179968531378], end [98.26006818184969, 0.0]
- candidate 207: start [0.0, 7.991098229467975], end [100.0, 11.923496828289338]
- exact intersection: [96.48849125449797, 11.785410307583726] — **proper** interior crossing (not endpoint).
- inside revised extent: True; clearance revised = 8.512 (old = -3.815).
- Both full segments and the intersection are clearly visible in `figures/hill-40-final-map.png`/`.svg`.

## Per-case table

| terrain | seed | lines | intersections | old extent | revised extent | min clearance | old-clipped | clipped now |
|---|---:|---:|---:|---|---|---:|---:|---|
| flat | 7 | 26 | 60 | [6.8, 1.1, 97.5, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.413 | 4 | 0 |
| flat | 40 | 28 | 72 | [-2.0, 3.1, 89.7, 93.3] | [-5.0, -5.0, 105.0, 105.0] | 5.977 | 5 | 0 |
| flat | 42 | 30 | 82 | [0.7, 15.6, 89.5, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.289 | 15 | 0 |
| flat | 101 | 35 | 81 | [2.8, 11.6, 102.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.000 | 4 | 0 |
| flat | 202 | 24 | 59 | [2.2, 1.3, 93.7, 89.7] | [-5.0, -5.0, 105.0, 105.0] | 5.324 | 8 | 0 |
| hill | 7 | 34 | 85 | [5.4, -2.0, 88.7, 97.2] | [-5.0, -5.0, 105.0, 105.0] | 5.178 | 9 | 0 |
| hill | 40 | 28 | 59 | [2.4, 7.8, 92.7, 97.9] | [-5.0, -5.0, 105.0, 105.0] | 5.989 | 4 | 0 |
| hill | 42 | 26 | 70 | [0.9, 2.3, 99.8, 93.9] | [-5.0, -5.0, 105.0, 105.0] | 5.053 | 7 | 0 |
| hill | 101 | 30 | 68 | [0.1, -2.0, 89.0, 97.6] | [-5.0, -5.0, 105.0, 105.0] | 5.534 | 4 | 0 |
| hill | 202 | 30 | 64 | [3.5, 1.6, 98.2, 93.8] | [-5.0, -5.0, 105.0, 105.0] | 5.050 | 8 | 0 |
| ridge | 7 | 23 | 36 | [24.6, -2.0, 102.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 6.977 | 3 | 0 |
| ridge | 40 | 24 | 58 | [11.3, -2.0, 75.1, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.499 | 8 | 0 |
| ridge | 42 | 22 | 30 | [-2.0, -2.0, 71.9, 102.0] | [-5.0, -5.0, 76.8, 105.0] | 5.091 | 0 | 0 |
| ridge | 101 | 19 | 36 | [14.4, -2.0, 94.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 6.572 | 3 | 0 |
| ridge | 202 | 16 | 24 | [-2.0, -2.0, 74.8, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 14.818 | 0 | 0 |
| shoulder | 7 | 21 | 33 | [14.6, -2.0, 94.3, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 8.866 | 2 | 0 |
| shoulder | 40 | 21 | 38 | [7.2, -2.0, 94.3, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.171 | 3 | 0 |
| shoulder | 42 | 17 | 32 | [15.3, -2.0, 80.4, 102.0] | [-5.0, -5.0, 83.4, 105.0] | 9.912 | 0 | 0 |
| shoulder | 101 | 17 | 27 | [6.3, -2.0, 102.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.398 | 1 | 0 |
| shoulder | 202 | 28 | 71 | [2.8, -2.0, 92.9, 93.8] | [-5.0, -5.0, 105.0, 105.0] | 5.987 | 6 | 0 |
| converging_valleys | 7 | 20 | 37 | [-2.0, -2.0, 98.9, 102.0] | [-5.0, -5.0, 101.9, 105.0] | 5.883 | 0 | 0 |
| converging_valleys | 40 | 17 | 30 | [0.6, -2.0, 98.9, 102.0] | [-5.0, -5.0, 101.9, 105.0] | 6.779 | 0 | 0 |
| converging_valleys | 42 | 17 | 30 | [-2.0, -2.0, 102.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.227 | 0 | 0 |
| converging_valleys | 101 | 10 | 17 | [-2.0, -2.0, 102.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 6.932 | 0 | 0 |
| converging_valleys | 202 | 13 | 21 | [-2.0, -2.0, 102.0, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.000 | 0 | 0 |
| twin_peaks | 7 | 28 | 59 | [-2.0, -2.0, 102.0, 89.7] | [-5.0, -5.0, 105.0, 105.0] | 7.210 | 2 | 0 |
| twin_peaks | 40 | 21 | 49 | [-2.0, 20.6, 92.9, 102.0] | [-5.0, -5.0, 105.0, 105.0] | 5.750 | 10 | 0 |
| twin_peaks | 42 | 22 | 45 | [-2.0, -2.0, 84.9, 97.7] | [-5.0, -5.0, 105.0, 105.0] | 7.021 | 4 | 0 |
| twin_peaks | 101 | 26 | 65 | [15.3, -2.0, 99.4, 97.8] | [-5.0, -5.0, 105.0, 105.0] | 5.424 | 4 | 0 |
| twin_peaks | 202 | 25 | 60 | [-2.0, -2.0, 93.3, 78.3] | [-5.0, -5.0, 105.0, 105.0] | 8.929 | 4 | 0 |

## Rendering anomalies

- No segment or intersection is clipped by the revised extent; no segment omitted; no artificial extension.
- Building numbers are drawn at each footprint's representative point (inside the polygon); numbers are the original `building_labels` (most cases 100 buildings; `shoulder-42` has 89, `converging_valleys-101` has 81 — true settlement property).
- Individual maps include a very small dark marker at each exact selected-line intersection; contact sheets and the 30-panel atlas omit the markers for clarity (intersections remain fully drawn continuously in red).
- No axial candidate IDs or line reference numbers are labelled on the maps.

## Files

- `figures/<terrain>-<seed>-final-map.png` / `.svg` — 30 individual maps (SVG text = editable building numbers).
- `figures/contact-<terrain>.png` — six 5-seed terrain contact sheets.
- `figures/contact-all-30.png` / `.svg` — 30-panel atlas (6 terrain rows × 5 seed columns).
- `rendering-verification.json` — per-case extents, intersection counts, clearances, hashes.
- `scripts/` — `exact_geometry.py`, `intersections.py`, `render_atlas.py`, `run_atlas.py`.
