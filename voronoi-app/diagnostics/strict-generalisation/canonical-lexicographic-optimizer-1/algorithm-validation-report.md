# Algorithm validation report — canonical lexicographic optimiser

Date: 2026-12-15
Algorithm version: `canonical-lexicographic-optimizer-1.0.0`
Module: `diagnostics/strict-generalisation/canonical-lexicographic-optimizer-1/scripts/canonical_lexicographic_optimizer.py`
Module SHA-256: `8a8860080dc445fd768215bb6acff76ee42b05c844cfa8aed736ae84aface84f`

## 1. Unit tests (constructed geometries)
`tests/test_optimizer_unit.py` — **24 passed**. Covers every required scenario: deletion-minimal
initial map; redundancy created by one-for-one depth improvement; multiple sequential
deletions; two-for-one after one-for-one; restart after cardinality decrease; F1-only..F5-only
invalid reductions; disconnected trial rejection; winding-rank preservation; global doorway
depth evaluation; cardinality-preserving one-for-one; strict lexicographic acceptance; cycle
prevention; budget exhaustion; complete-neighbourhood termination; deterministic replay; stable
input fingerprints; partial-vs-complete reporting; previously-seen selections; best-found vs
globally-optimal flags; checkpoint restart.

## 2. Acceptance tests (real Hill 40 / Flat 40)
`tests/test_acceptance_regressions.py` — **3 passed**. Full suite **27 passed**.

## 3. Existing regression suites (unchanged)
| Suite | Result |
|---|---|
| canonical-axial-restoration-1 | 12/12 passed |
| canonical-six-terrain-seed40-1 | 15/15 passed |
| canonical-multiseed-30-1 | 26/26 passed |
| canonical-lexicographic-optimizer-1 (new) | 27/27 passed |

## 4. Frozen input hashes (unchanged)
- 30-case `master-results.csv`: `8a1d57c7…` (full: `8a1d57c7738fdc2ecd61ad9ec1ce6e987436c831bf9a84fe008639f1025998c2`)
- Hill 40 `hill40-selection-results.json`: `85db1c16…`
- Hill 40 `hill40-topological-results.json`: `aa7868fe…`
- Flat 40 `optimised-selection.json`: `18a92374…`
- Flat 40 exact regions: `b0eb7f7a…`

## 5. Hill 40 acceptance regression
- 592 regions, 1,492 candidates, 100 doorways, required rank 17.
- Deletability confirmed: 1400, 1417, 1439, 1486 each individually removable → True.
- Optimiser: 32 → **28** lines (4 deletions + 3 one-for-one depth exchanges), md 1.1214 →
  **1.1521**, rank 17, F1–F5 PASS. **Matches the Hill 40 experiment benchmark** (28 lines,
  1.1521). No regression.

## 6. Flat 40 acceptance regression
- 596 regions, 1,534 candidates, 100 doorways, required rank 24.
- Start: completed supplementary 28-line optimised map, md 1.0236363636, F1–F5 PASS.
- Optimiser: 28 → **28** lines, md unchanged, rank 24, F1–F5 PASS. The completed 28-line map
  is already deletion-minimal and two-for-one irreducible; no smaller map found.

## 7. Deterministic replay
Same start → identical selection and depth on repeated runs (unit test `test_deterministic_replay`);
saved acceptance selections re-certified from fresh problem builds.

## 8. Performance
The optimiser caches feasibility and doorway-depth by sorted-selection fingerprint. Full
Hill 40 regression (`budget=80000`) ran to the known optimum; Flat 40 converged with no change.
The one-for-one depth pass is the dominant cost (doorway-depth evaluation over fast-feasible
candidates); feasibility certification is second (full certifier ~1.4 s, only on fast-True).

## 9. Failures and resolutions
- Initial test-fixture bug: `build(P)` captured `P.required` before the test mutated it — fixed
  by constructing the fake problem with `required=4` directly.
- Performance bug: `md_doorway` recomputed the selected set inside its BFS inner loop — fixed
  by hoisting the coordinate set; `_two_for_one_candidates` now uses precomputed region sets.
- No correctness regression remains. **Clear to proceed to Phase II (30-case reprocessing).**
