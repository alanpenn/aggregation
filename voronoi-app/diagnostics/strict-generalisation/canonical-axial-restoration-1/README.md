# Canonical axial-map restoration — Flat 40 & Hill 40

Restores a single authoritative axial-map generation + certification pipeline on the exact
proved_global maximal convex cover, per the `canonical-axial-pipeline-audit-1` specification.
Read-only w.r.t. production/frozen data; nothing committed.

## What was done
- **Checkpoint 1 (certification).** Reproduced Flat 40 exact-596 / 1,534-candidate / 28-line
  reference (pool SHA and historical ids confirmed). Closed the F2 gap with a single
  authoritative `certifier.evaluate` (F1–F5 per-constraint certificate). Added an explicit
  region-model loader that refuses float `regions_wkb` for canonical runs. 12 regression tests pass.
- **Checkpoint 2 (geometry).** No exact Hill 40 cover existed; generated one with the original
  directed face-extension crawler: **592 proved_global regions**, 100% coverage, 0 unresolved /
  0 non-maximal / 0 duplicates / 0 strict subsets. Exact candidate pool verified.
- **Checkpoint 3 (selection).** Hill 40 canonical map **32 lines**, all F1–F5, deletion-minimal.
  Fixed-cardinality topological optimisation reduces fixed-doorway mean depth 1.2168 → **1.1214**
  (−7.8%) at constant cardinality.

## Key files
- `canonical-specification.json`, `source-provenance.json`, `method.md`, `report.md`
- `flat40-regression.json`, `certification-f2-audit.json`, `certification-regression-results.json`,
  `region-loader-audit.json`
- `hill40-input-inventory.json`, `hill40-exact-cover.json`, `hill40-maximality-certificate.json`,
  `hill40-selection-results.json`, `hill40-topological-results.json`,
  `flat40-hill40-comparison.csv`, `performance.json`, `progress.json`, `run.log`
- `scripts/` (certifier, canonical_core_restored, hill40_cover_generate, hill40_restoration,
  verify_exact_cover, topological_eval, make_figures, assemble_reports)
- `tests/` (12 tests), `figures/` (8 figures)

Run tests: `.venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-axial-restoration-1/tests -q`
