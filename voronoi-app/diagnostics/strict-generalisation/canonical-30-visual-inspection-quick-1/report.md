# Report — quick visual inspection atlas (final 30-case lexicographic maps)

## What was used

- Saved final maps and certificates from `diagnostics/strict-generalisation/canonical-30-lexicographic-reoptimisation-1/results/<terrain>-<seed>.json` (the reprocessed 30-case dataset after the modified optimiser).
- Exact maximal convex regions from each case's frozen exact cover (as recorded in result provenance).
- Original building footprints and building numbers from the frozen settlement (`building_labels`).
- **No optimisation was rerun.** Geometry, convex regions and candidate pools were not regenerated.

## Verification (before plotting each case)

Each saved final selection was reloaded and re-certified with `certifier.evaluate` against a freshly rebuilt canonical F1–F5 problem (rebuilt from the persisted frozen inputs; fingerprints confirmed equal to the saved result).

- Cases re-certified and replayed correctly: **30/30**.
- Cases that failed verification: **0** (none).
- All 30: cardinality matches saved, F1–F5 verdicts match, winding rank == required, doorway mean depth matches saved, 0 unreachable doorway pairs, input fingerprints match.

## Figures produced

- 30 per-case maps: `figures/<terrain>-<seed>-final-map.png` (+ `.svg`).
- 6 terrain contact sheets: `figures/contact-<terrain>.png`.
- 1 full 30-panel atlas: `figures/contact-all-30.png`.
- `visual-inspection-index.csv`.

## Per-case index

| Terrain | Seed | Final lines | Doorway md | Replay | Figure |
|---|---:|---:|---:|---|---|
| flat | 7 | 26 | 1.4954 | True | figures/flat-7-final-map.png |
| flat | 40 | 28 | 1.0236 | True | figures/flat-40-final-map.png |
| flat | 42 | 30 | 0.8651 | True | figures/flat-42-final-map.png |
| flat | 101 | 35 | 1.1014 | True | figures/flat-101-final-map.png |
| flat | 202 | 24 | 0.9754 | True | figures/flat-202-final-map.png |
| hill | 7 | 34 | 1.0495 | True | figures/hill-7-final-map.png |
| hill | 40 | 28 | 1.1521 | True | figures/hill-40-final-map.png |
| hill | 42 | 26 | 1.0297 | True | figures/hill-42-final-map.png |
| hill | 101 | 30 | 1.0057 | True | figures/hill-101-final-map.png |
| hill | 202 | 30 | 1.5182 | True | figures/hill-202-final-map.png |
| ridge | 7 | 23 | 1.5139 | True | figures/ridge-7-final-map.png |
| ridge | 40 | 24 | 1.0428 | True | figures/ridge-40-final-map.png |
| ridge | 42 | 22 | 2.0693 | True | figures/ridge-42-final-map.png |
| ridge | 101 | 19 | 1.0279 | True | figures/ridge-101-final-map.png |
| ridge | 202 | 16 | 1.2453 | True | figures/ridge-202-final-map.png |
| shoulder | 7 | 21 | 1.2673 | True | figures/shoulder-7-final-map.png |
| shoulder | 40 | 21 | 0.9776 | True | figures/shoulder-40-final-map.png |
| shoulder | 42 | 17 | 0.9081 | True | figures/shoulder-42-final-map.png |
| shoulder | 101 | 17 | 1.0628 | True | figures/shoulder-101-final-map.png |
| shoulder | 202 | 28 | 0.8848 | True | figures/shoulder-202-final-map.png |
| converging_valleys | 7 | 20 | 1.0556 | True | figures/converging_valleys-7-final-map.png |
| converging_valleys | 40 | 17 | 0.8905 | True | figures/converging_valleys-40-final-map.png |
| converging_valleys | 42 | 17 | 0.7671 | True | figures/converging_valleys-42-final-map.png |
| converging_valleys | 101 | 10 | 0.4682 | True | figures/converging_valleys-101-final-map.png |
| converging_valleys | 202 | 13 | 0.9051 | True | figures/converging_valleys-202-final-map.png |
| twin_peaks | 7 | 28 | 0.9560 | True | figures/twin_peaks-7-final-map.png |
| twin_peaks | 40 | 21 | 0.8515 | True | figures/twin_peaks-40-final-map.png |
| twin_peaks | 42 | 22 | 0.8129 | True | figures/twin_peaks-42-final-map.png |
| twin_peaks | 101 | 26 | 0.8594 | True | figures/twin_peaks-101-final-map.png |
| twin_peaks | 202 | 25 | 0.7537 | True | figures/twin_peaks-202-final-map.png |

## Notes

- Building counts vary by settlement: most cases have 100 numbered buildings, but `shoulder-42` has 89 and `converging_valleys-101` has 81 (true settlement property, not a plotting error). Building numbers are the frozen `building_labels`; numbers are placed at each footprint's representative point (inside the polygon).

- Figure styling: white background; red final axial lines; filled grey building footprints with building numbers; light blue exact convex-region outlines; consistent extent/orientation within each terrain (all cases on the 0–100 grid).
- No axial line IDs or candidate numbers are labelled.
- Nothing committed or pushed; no code or frozen-data changed; no earlier experiment folder overwritten.
