# Canonical six-terrain seed-40 axial-map study

Extends the restored canonical exact axial-map pipeline to Ridge, Shoulder, Converging Valleys
and Twin Peaks (seed 40), alongside the completed Flat 40 and Hill 40 references. Every map is
built on **proved_global** maximal convex spaces, certified F1–F5, compact-selected, then
topologically mean-depth optimised at fixed cardinality. Angular criteria are excluded.

## Results at a glance

| Terrain | Exact regions | Candidates | Req. rank | Compact lines | MD before → after | Δ % | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| Flat 40 | 596 | 1,534 | 24 | 28 | n/a (reference) | — | certified feasible (19≤N*≤28) |
| Hill 40 | 592 | 1,492 | 17 | 32 | 1.217 → 1.121 | 7.8 | best-found |
| Ridge 40 | 569 | 1,614 | 12 | 24 | 1.150 → 1.043 | 9.3 | best-found |
| Shoulder 40 | 587 | 1,562 | 11 | 26 | 1.225 → 0.931 | 24.1 | best-found |
| Converging Valleys 40 | 548 | 1,273 | 6 | 18 | 0.986 → 0.804 | 18.4 | best-found |
| Twin Peaks 40 | 559 | 1,469 | 10 | 23 | 0.949 → 0.752 | 20.8 | best-found |

All new canonical maps pass the full F1–F5 certifier and replay exactly from disk.

## Layout
- `scripts/` — `terrain_inputs`, `canonical_problem`, `cover_generate`, `terrain_run`,
  `replay_verify`, `make_figures`, `make_synthesis_figures`, `synthesise`, `assemble_meta`,
  plus verbatim `certifier`, `topological_eval`, `verify_exact_cover`.
- `ridge-40/`, `shoulder-40/`, `converging_valleys-40/`, `twin_peaks-40/` — per-terrain
  `cover-summary.json`, `maximality-certificate.json`, `selection-results.json`,
  `topological-results.json`, `replay-verification.json`, `figures/`, `work/` (checkpointed cover).
- `input-inventory.json`, `reference-regression.json`, `master-results.csv`,
  `six-terrain-comparison.csv`, `approximate-vs-canonical.csv`, `performance.json`,
  `resource-monitor.csv`, `progress.json`, `experiment-config.json`, `method.md`, `report.md`.
- `figures/` — six-terrain synthesis figures.
- `tests/test_six_terrain.py` — 15 tests (run with `-m pytest .../tests -q`).

No commit or push is performed by this experiment; outputs await review before preservation.
