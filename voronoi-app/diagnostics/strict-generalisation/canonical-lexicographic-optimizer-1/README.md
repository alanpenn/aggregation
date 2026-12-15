# Canonical lexicographic axial-map optimiser (Phase I)

A reusable, separately versioned canonical axial-map optimiser with the **strict lexicographic
objective** `min(N_lines, MD_doorway)` and **post-exchange cardinality closure**.

- Algorithm version: `canonical-lexicographic-optimizer-1.0.0`
- Module: `scripts/canonical_lexicographic_optimizer.py` (`LexicographicOptimizer`, `SearchStats`)

## Why
The Hill 40 study showed that deletion minimality established before topological
optimisation is not retained after one-for-one exchanges (the optimised 32-line map had four
deletable lines). This optimiser re-establishes deletion minimality (deletion + two-for-one)
after every accepted topological exchange and keeps searching for cardinality reductions.

## Validation
- Unit tests (constructed geometries): `tests/test_optimizer_unit.py` — 24 tests.
- Acceptance regressions (real Hill 40 / Flat 40): `tests/test_acceptance_regressions.py`.
- Full suite: `.venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/tests -q`
  → **27 passed**.
- Existing regressions still pass: axial restoration 12/12, seed-40 15/15, multiseed 26/26.
- See `regressions/hill40-regression.json` and `regressions/flat40-regression.json`, and
  `algorithm-validation-report.md`.

## Hill 40 / Flat 40 results
- **Hill 40**: historical optimised 32-line map → **28 lines** (4 deletions: 1400, 1417, 1439,
  1486; 3 one-for-one depth exchanges), md 1.1214 → **1.1521**, rank 17, F1–F5 PASS. Matches
  the Hill 40 experiment benchmark.
- **Flat 40**: completed supplementary 28-line map → **28 lines** (no reduction; already
  deletion-minimal and two-for-one irreducible), md 1.0236363636 unchanged, rank 24, F1–F5 PASS.

## Files
- `scripts/canonical_lexicographic_optimizer.py` — the optimiser.
- `scripts/run_acceptance_regressions.py` — Hill/Flat acceptance runners.
- `tests/` — unit + acceptance tests.
- `regressions/` — saved acceptance-regression outputs.
- `method.md`, `algorithm-validation-report.md`, `experiment-config.json`, `README.md`.
