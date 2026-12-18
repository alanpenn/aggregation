# Canonical axial-map optimiser v1.0.0 — Streamlit integration

The validated canonical axial-map optimiser is exposed in the Streamlit application
(`app/streamlit_app.py`) as a new axial-map selection mode:

**Canonical axial map – Lexicographic optimiser v1.0.0**

## Where it lives
- *Axial-map selection* sidebar control → first option (recommended). It is now the default
  selection method; the existing complementary, greedy and experimental angular modes remain
  available unchanged.
- UI: `app/canonical_axial_ui.py` (`METHOD`, `run_canonical_mode`, `render_map`).
- Shared adapter: `src/voronoi_app/canonical_axial.py` — imports the frozen research
  implementation directly (no duplicated optimiser):
  `diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/scripts/canonical_lexicographic_optimizer.py`
  (`canonical-lexicographic-optimizer-1.0.0`), the exact certifier
  (`certifier.evaluate`, `canonical-f1f5-certifier-1.0.0`) and `topological_eval`.

## Exact inputs only
The adapter loads saved exact canonical geometry (proved_global maximal convex-space cover +
exact admissible candidate pool + exact F1–F5 problem) for a chosen terrain/seed. Approximate
float convex regions are refused (`CanonicalInputError`). If any required exact input file is
missing, the missing stage is reported rather than substituting approximate geometry.

## Workflow
1. Select a canonical configuration (terrain — seed) with saved exact geometry (30 available).
2. Optionally adjust the cardinality (two-for-one) and topological (one-for-one) budgets; the
   validated v1.0.0 defaults are pre-filled and budgets are reflected in the result metadata.
3. Click **Run canonical lexicographic optimisation** (`run_canonical`). The result is cached
   in session state by a cache key built from the settlement, region-set and candidate-pool
   fingerprints plus the algorithm version, configuration and certifier version — never by
   terrain/seed alone. Ordinary widget changes do not recompute the map.
4. Outputs: exact maximal convex-region count, axial candidate count, selected line count,
   lines removed, F1–F5 status, required/achieved winding rank, doorway mean depth,
   conventional internal axial mean depth, graph diameter, mean axial degree, search
   completion/budget status, and algorithm version. The result is always labelled
   *best-found* and never *proven globally optimal*.
5. Map: numbered building footprints, prominent red selected axial lines, optional exact
   convex-space overlay, doorway points and intersection markers; complete plotting extent
   (union of building and selected-segment bounding boxes + ≥5% margin, equal aspect) so no
   selected line or intersection is clipped. No candidate IDs are labelled on the map.
6. Comparison: initial (saved reference) vs final selection line counts, doorway mean depth,
   lines removed/added, percentage cardinality reduction and depth change, plus a line-change
   overlay.

## Acceptance (verified)
- Hill 40: 32 → 28 lines, F1–F5 PASS, winding rank 17, doorway md ≈ 1.1521; final selection
  identical to the saved reference.
- Flat 40: 28 → 28 lines, F1–F5 PASS, winding rank 24, doorway md ≈ 1.0236363636; identical to
  the saved reference.

## Tests
`tests/test_canonical_axial_streamlit.py` — shared-optimiser use, exact input loading,
approximate-input rejection, F1–F5, winding rank, lexicographic objective, post-exchange
deletion, budget reporting, determinism, cache keys, metrics, building numbers, full plotting
extent, Hill 40 boundary intersection visibility, missing-input errors, preservation of
existing modes, and job completed/interrupted state.
