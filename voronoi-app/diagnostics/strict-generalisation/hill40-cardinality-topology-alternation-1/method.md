# Method

## Objective
Lexicographic minimisation of (selected line count, then fixed-doorway topological mean depth)
for the canonical Hill seed-40 axial map. **No angular criterion is computed anywhere.**

## Frozen baseline (unchanged)
- Exact globally maximal convex regions: 592 (exact cover, `enumeration_complete`).
- Exact admissible axial candidates: 1,492; doorways: 100; required winding rank: 17.
- Compact 32-line map (md 1.2167676768) and topologically optimised 32-line map (md
  1.1214141414), both F1–F5. Read from the saved records; not reconstructed.

## Preflight
Branch/HEAD recorded; both references loaded (32 distinct IDs each), re-certified F1–F5, mean
depths recomputed, all 4,950 doorway pairs reachable; existing canonical regression suites run
(`canonical-axial-restoration-1/tests` 12/12).

## Exchange implementation audit (frozen code, not modified)
- `delete`: repeated single-line removal under fast F1–F5 + rank gate, confirmed by the full
  certifier; stops when no single removal is feasible.
- `two_for_one`: `S − {a,b} + {c}`, one fewer line; deterministic pair order, budget-capped;
  **stops early after an accepted move and restarts** (so a fixed budget is a *number of
  trials*, not a guarantee of a complete pass).
- `stage_a`: greedy coverage seed → exact rank repair → connectivity closure → deletion →
  bounded two-for-one → re-deletion.
- `stage_b`: fixed-cardinality one-for-one depth minimisation. Audit finding: it contains a
  hardcoded inner cap (`while tested < 20000`) independent of the declared `budget`, and also
  restarts after each accepted move — so its termination does **not** strictly agree with its
  declared budget and it does not guarantee a complete pass. This experiment implements its own
  complete-pass depth optimiser (`run_experiments.one_for_one_depth`) rather than reusing it.
- `rank_repair` / `connect`: add lines to raise GF(2) winding rank / reduce components.
- `two_for_one_pass` and `one_for_one_depth` (this experiment) use complete deterministic passes
  and record whether a pass was budget-truncated.

## Efficient feasibility (`hill_engine.Engine`)
Reusable incidence structures: candidate→region, candidate→doorway, candidate intersection
adjacency (CSR), exact clearance per line, and GF(2) winding rank. Fast prefilter tests F1
(region coverage), F2 (doorway coverage), F5 (clearance), F3 (BFS over the candidate graph) and
F4 (exact winding rank) — all using the *same* predicates the certifier uses. **A fast-True is
always confirmed by `certifier.evaluate` before acceptance**, so the fast filter can only
avoid work, never admit an infeasible map; it rejects only on necessary-condition violations
(conservative-safe). Validated against the full certifier on the references and 46 one-for-one
neighbours (0 false rejections, 0 false admissions). Fast doorway mean depth reproduces
`topological_eval` exactly on sampled selections.

## Experiment A — direct reduction
From the optimised 32-line map: complete deletion pass, then two-for-one with candidates
restricted to lines covering all regions uniquely covered by the removed pair (a conservative
necessary F1 condition). Repeated until stationary. Counts of tested moves, acceptances, and
budget status recorded.

## Experiment B — alternating
Independent start from the original 32-line map. Deletion + two-for-one to stationary, then
one-for-one depth optimisation (complete passes, fast md + full-certifier confirmation), and
after each accepted depth change re-attempt deletion + two-for-one, restarting depth optimisation
at any new cardinality. Strict lexicographic objective throughout.

## Experiment C — cardinality escape
From the 28-line deletion core, enumerate feasible one-for-one neighbours (depth irrelevant).
For each neighbour, test single-line deletion (complete) and a two-for-one reduction (bounded,
priority-ordered restricted candidates). Accept any reduction, reapply deletion, restart.
This is **not** claimed equivalent to exhaustive three-for-two optimisation.

## Three-for-two diagnostic (optional, separate)
Direct `S − {a,b,c} + {d,e}` (→ fewer lines) with coverage-pruned {d,e}, priority-ordered.
Reported separately from Experiment C; budget-limited.

## Integrity
Frozen references and the exact cover are read-only. Replay: every saved final map is reloaded
from disk and re-certified from a freshly rebuilt problem; fingerprints must match.
