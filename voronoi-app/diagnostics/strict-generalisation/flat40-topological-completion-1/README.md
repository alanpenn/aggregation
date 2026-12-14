# Flat 40 topological completion

Measures the frozen Flat 40 28-line map's topological performance and finds an improved
same-cardinality 28-line selection, using the SAME procedure/evaluator as the other canonical
cases. The frozen 28-line map and certificate are unchanged. Preserved as a versioned
supplement (see `preservation-report.md`).

## Result
- Historical 28-line: doorway mean depth **1.0697** over 4,950 pairs (internal 2.2989, degree
  5.14, diameter 5).
- Optimised 28-line (12 accepted one-for-one exchanges; two-for-two found 0): **1.0236**
  (**−4.31%**), 28 lines, F1–F5, rank 24, replays exactly.
- Status: **best-found** (locally stationary under tested neighbourhoods; not globally optimal).

## Files
- `input-verification.json` — hashes vs frozen seed-40 manifest (all match).
- `baseline-topology.json` — historical measurements + attachment convention + fingerprints.
- `optimised-selection.json`, `optimised-certificate.json` — new map + full certifier + replay.
- `exchange-history.csv`, `topological-comparison.csv`, `improvement.json`.
- `canonical-30-completed-topology.csv` — derived 30-case dataset (only Flat 40 filled).
- `flat40-completion-provenance.json` — provenance; other 29 unchanged.
- `regression-results.json`, `method.md`, `report.md`, `figures/`, `tests/`.

## Verify
`.venv/bin/python -m pytest diagnostics/strict-generalisation/flat40-topological-completion-1/tests -q`
→ 6 passed.
