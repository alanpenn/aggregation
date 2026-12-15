# Canonical 30-case lexicographic reoptimisation — Phase II

Applies the validated lexicographic cardinality-first optimiser
(`canonical-lexicographic-optimizer-1.0.0`, commit `8ca2ef9`) uniformly to all 30 preserved
canonical configurations (6 terrains × 5 seeds), producing a **separately versioned
comparative dataset**. No frozen dataset, reference selection, certificate or convex-region
set was modified; nothing is regenerated.

## Headline results

- **15 of 30 configurations reduced cardinality**, 38 lines removed in total (mean 4.63%,
  median 1.39%, max reduction 5 lines).
- **All 30 final maps pass F1–F5 and independently replay** (fresh problem rebuild +
  re-certification, matching fingerprints).
- Cardinality-first means doorway mean depth is allowed to worsen: 12 cases worsened, 4
  improved, 14 unchanged in depth (the unchanged ones are mostly the cases whose cardinality
  also did not change).

## Method
Same optimiser version, same F1–F5 semantics, same neighbourhoods (deletion + restricted
two-for-one + one-for-one depth), same candidate ordering (descending length, then id), same
budgets (two-for-one 80 000, one-for-one 80 000, complete deletion), same doorway evaluator,
same stopping rules for every configuration. Each case starts from its **best preserved
optimised map** (the 24 non-seed-40 cases from `canonical-multiseed-30-1`, the four seed-40
terrain references, the Flat 40 completed 28-line optimised map, and the Hill 40 historical
32-line optimised map).

## Files
- `scripts/resolve30.py` — unified resolver (problem, fingerprints, best start selection, hashes).
- `scripts/run30.py` — deterministic resumable queue; writes `results/<terrain>-<seed>.json`.
- `scripts/build_comparison.py` — builds the comparison and summary CSVs.
- `results/` — per-case JSON (full precision): start/final selection, certificate, metrics,
  history, stats, replay, performance, provenance.
- `canonical-30-lexicographic-comparison.csv` — old vs revised per configuration.
- `canonical-30-lexicographic-summary.csv` (+ `.json`) — aggregate statistics.
- `report.md`, `manifest.json`.

## Verify
`.venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/tests -q`
→ 27 passed (optimiser unit + Hill/Flat acceptance regressions).
