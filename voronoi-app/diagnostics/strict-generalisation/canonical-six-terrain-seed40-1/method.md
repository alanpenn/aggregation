# Method

Extends the restored canonical pipeline (`canonical-axial-restoration-1`) to Ridge, Shoulder,
Converging Valleys and Twin Peaks (seed 40). Read-only w.r.t. production and frozen data; no
settlement or candidate regeneration; nothing committed. Source code reuses the exact
restoration predicates unchanged (`certifier.py`, `topological_eval.py`, `verify_exact_cover.py`
copied verbatim; `canonical_problem.py` mirrors `CanonicalProblem` with a generic terrain
constructor). Angular metrics are not computed anywhere.

## Baseline
HEAD `d0bdd0a` (preservation commit `d0bdd0a8dd5d9a4369ee14771f7380740518b2f5`); Flat 40
regions SHA `b0eb7f7a…`, Hill 40 the 32-line reference. Both re-run at experiment start and
end: 12/12 restoration tests pass; reference hashes unchanged.

## Phase A — inputs
`scripts/terrain_inputs.py` resolves each terrain's frozen settlement/topology/candidates from
`aggregation-data/strict-generalisation/cross-terrain-constructive-1/inputs.json`, locating
each record ID in whichever experiment dir holds it (`extended-terrain-1` for flat/ridge/
shoulder/twin; `facewise-1` for hill/cvv). Candidate pools verified: 1,614 / 1,562 / 1,273 /
1,469 with zero duplicate coordinate pairs — matching the historical approximate figures.

## Phase B — exact cover (`scripts/cover_generate.py`)
Directed face-extension crawler (`ExternalCommittedCrawler` + `SessionReplay`) run in one
long-lived, per-batch-checkpointed session (same algorithm/decisions as the restored Hill 40
cover). On completion: independent `Checker.witness` geometry validation per circuit, global
maximality facets (`blocked_facets`), and an exact coverage overlay. Result per terrain:
proved_global facets, 100% coverage, 0 unresolved, 0 non-maximal. `scripts/verify_exact_cover.py`
additionally certifies convexity, domain containment, no duplicates, no strict subsets.

## Phase C — candidates
Exact pools reused unchanged (provenance: candidate record IDs recorded in each
`selection-results.json`). Float `regions_wkb` never enters the canonical problem.

## Phase D/E — canonical selection (`scripts/terrain_run.py`)
`canonical_problem.canonical_terrain_problem` builds the F1–F5 problem (exact-ring doorway
incidence via `halfplanes`, positive-interior coverage, CirculationSignatures, candidate_graph).
Stage A: greedy coverage seed → winding-rank repair (single- then bounded two-line additions)
→ connectivity closure → deletion under exact F1–F5 → bounded two-for-one → re-deletion.
Search budgets: two-for-one 80,000; stage-B 80,000. Each accepted map is certified with
`certifier.evaluate` (F1–F5 per-constraint).

## Phase F — topology
Fixed-cardinality 1-for-1 exchanges minimising fixed-doorway mean line-change over all 4,950
doorway pairs (door attaches free to any selected line with positive-interior incidence).
Every accepted exchange re-checks F1–F5. Internal axial mean depth, degree, diameter, depth
distribution and zero-depth proportion are reported alongside.

## Phase G — replay (`scripts/replay_verify.py`)
Each saved selection is reloaded from disk, the problem rebuilt from scratch, and re-certified
— fingerprints (settlement / candidate / region / doorway) must match the saved certificate.

## Interpretive caveats
Single seed (40), chosen as a visually satisfactory reference — not an unbiased sample. All
line counts are **best-found** (deletion-minimal, bounded exchanges); no global lower bound is
certified. Canonical vs approximate line counts are **not** a like-for-like selector
comparison because the convex-region constraint sets differ.
