# Canonical axial maps — 30-configuration multi-seed replication

Replicates the frozen canonical axial-map pipeline across six terrains × four seeds
(7, 42, 101, 202), combined with the frozen seed-40 references to form a 30-case dataset.
Replication only: no algorithm change, no angular objective, nothing committed.

## Status
All **24 new cases complete and F1–F5 feasible**, replayed exactly. Combined with the six
frozen seed-40 references = **30 cases**. Frozen seed-40 datasets/certificates unchanged.

## Result summary (24 new cases; min–max across seeds)
| Terrain | Exact regions | Candidates | Req. rank | Compact lines | Optimised MD | Improvement % |
|---|---:|---:|---:|---:|---:|---:|
| Flat | 521–594 | 1433–1592 | 17–26 | 24–36 | 0.861–1.419 | 7.4–14.1 |
| Hill | 629–694 | 1429–1535 | 15–19 | 30–37 | 0.877–1.504 | 10.5–22.8 |
| Ridge | 515–550 | 1436–1596 | 1–6 | 16–23 | 1.028–2.054 | 10.3–41.1 |
| Shoulder | 448–678 | 1176–1640 | 4–16 | 17–28 | 0.885–1.267 | 9.6–23.7 |
| Converging Valleys | 354–605 | 1048–1549 | 3–7 | 10–20 | 0.468–1.075 | 2.4–13.1 |
| Twin Peaks | 591–680 | 1422–1615 | 13–16 | 25–28 | 0.681–0.956 | 6.3–24.8 |

Mean same-cardinality topological improvement across the 24 cases: **15.1%**.

## Provenance
- HEAD = frozen commit `30cb6c4` (tree identical; `src/`/`experiments/` unchanged).
- Seeds 42 use frozen archive records; seeds 7/101/202 are regenerated from the frozen
  configuration using the frozen pipeline — proven byte-identical to archived seed-42 records
  (`reproduction-compatibility.json`). Per-case `source` recorded in `master-results.csv`.

## Layout
- `scripts/` — `ms_inputs`, `ms_cover`, `ms_select`, `ms_batch`, `ms_synthesise`, `ms_figures`,
  plus copied shared modules (`canonical_problem`, `certifier`, `topological_eval`,
  `verify_exact_cover`). Selection reuses the frozen seed-40 search primitives unchanged; F3
  bridge and F4 ring-closure repairs are added post-Stage-A to close stalled constraints.
- `<terrain>-<seed>/` — `cover-summary.json`, `cover/work/` (checkpoint), `selection-results.json`,
  `topological-results.json`, `replay-verification.json`, `run.log`, `regenerated-inputs/` where relevant.
- `master-results.csv` (30 cases), `matrix_*.csv` (terrain×seed), `synthesis.json`,
  `reproduction-compatibility.json`, `method.md`, `report.md`.
- `figures/` — terrain×seed heatmaps + lines-vs-rank.
- `tests/test_multiseed.py`.

## Verification
`.venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-multiseed-30-1/tests -q`
→ 26 passed; all 24 replays OK; seed-40 suite 15/15 unchanged.
