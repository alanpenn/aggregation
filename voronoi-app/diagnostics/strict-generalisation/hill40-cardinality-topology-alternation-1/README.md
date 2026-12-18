# Hill 40 cardinality/topology alternation

Investigates whether the canonical Hill seed-40 axial map can be reduced below 32 lines by
interleaving topological one-for-one exchanges with cardinality-reducing operations
(deletion and two-for-one), and whether an initially depth-worsening one-for-one exchange can
unlock a reduction. **No angular objective.** This is experimental research; it does not
commit, push, or modify frozen references.

## Headline result

The **historical topologically optimised 32-line Hill 40 map was not deletion-minimal.**
Deleting lines **1400, 1417, 1439, 1486** (each individually and jointly) preserves full
F1–F5 and the exact winding rank 17, giving a certified **28-line map**. The saved
`deletion_minimal: True` annotation applied to the *compact stage-A* map, not the optimised map.

The resulting 28-line map is **deletion-minimal** and **two-for-one irreducible under a complete
restricted two-for-one enumeration** (121,403 trials, no budget exhaustion, 0 accepted).

| Method | Start | Final | Final doorway MD | F1–F5 | Search status |
|---|---:|---:|---:|---|---|
| Original compact map | 32 | 32 | 1.2168 | PASS | Historical |
| Original topological map | 32 | 32 | 1.1214 | PASS | Historical |
| A – Direct reduction | 32 | **28** | 1.1572 | PASS | deletion-complete + two-for-one-complete |
| B – Alternating | 32 | **28** | 1.1521 | PASS | depth-opt stationary at 28 |
| C – Cardinality escape | 32 | 28 | 1.1521 | PASS | 308 feasible 1-for-1 neighbours; deletion-complete, two-for-one bounded; 0 escapes |
| three-for-two (diagnostic) | 28 | 28 | – | – | priority-ordered, budget-limited; 0 accepted |

Cardinality drops 32 → 28 (a genuine reduction). Doorway mean depth moves 1.1214 → 1.1521 at
28 lines: this is a **cardinality gain, not a depth improvement** — fewer lines means longer
doorway paths. The lexicographic objective (fewer lines first) prefers 28 lines at 1.1521 over
32 lines at 1.1214.

## Answers to the final-analysis questions

1. **Is the optimised 32-line map deletion-minimal?** No — 4 lines can be removed (→ 28).
2. **Two-for-one irreducible?** Yes under the *complete restricted* enumeration of the 28-line
   core (121,403 trials, exhaustive over coverage-pruned candidates). The 32-line map was not
   tested exhaustively for two-for-one (deletion dominates first).
3. **Does alternating find < 32?** Yes: 28 lines (via the initial deletion).
4. **Can a depth-worsening one-for-one unlock a reduction?** No evidence within the explored
   neighbourhood: of 308 feasible one-for-one neighbours of the 28-line core, complete
   deletion-escape found 0 and bounded two-for-one-escape (924,000 trials) found 0.
5. **Does cardinality escape outperform two-for-one?** No: escape found no reduction that
   ordinary deletion/two-for-one had not already found (the 28-line core is already the result
   of plain deletion).
6. **Does the reduced map preserve rank 17?** Yes, measured winding rank 17 in every accepted map.
7. **Depth vs 1.1214?** Worse (1.1521) at 28 lines — expected for a strict cardinality reduction.
8. **Effort?** Two-for-one complete (28 core): ~97 s / 121k trials. Depth one-for-one full
   sweeps: ~26 s / 41k trials. C: ~16 min for 308 neighbours + 924k escape trials.
9. **General enough for the other 29 cases?** Plausibly valuable as a cheap post-check:
   *always test deletion on the optimised map* (not just the compact map); here that single step
   gave the entire 32→28 gain at negligible cost.
10. **What remains unproven?** Global cardinality minimality (no lower bound established);
    three-for-two irreducibility (diagnostic was budget-limited); two-for-one irreducibility of
    the *32-line* map (untested exhaustively).

## Files
- `README.md`, `method.md`, `report.md`, `experiment-config.json`, `input-inventory.json`
- `reference-regression.json` — both references re-certified; frozen hashes unchanged.
- `algorithm-a-results.json`, `algorithm-b-results.json`, `algorithm-c-results.json`
- `algorithm-a-deletion-check.json`, `c-neighbour-count.json`, `c-deletion-escape.json`,
  `c-twoforone-escape.json`, `depth-opt-28-results.json`, `three-for-two-diagnostic.json`
- `comparison.csv`, `exchange-history.csv`, `search-coverage.json`, `replay-verification.json`,
  `performance.json`, `resource-monitor.csv`, `checkpoint-manifest.json`
- `accepted-map-28-certificate.json` — full F1–F5 certificate of the 28-line result.
- `figures/` — 8 scientific figures (exact maximal-convex-space coverage overlays).
- `scripts/` — `hill_engine.py` (search engine), `run_experiments.py`, `make_figures.py`.
- `tests/` — `test_alternation.py`.

## Verify
`.venv/bin/python -m pytest diagnostics/strict-generalisation/hill40-cardinality-topology-alternation-1/tests -q`
→ 10 passed.
