# Canonical lexicographic axial-map optimiser — method

## Objective
Strict lexicographic minimisation of `(N_lines, MD_doorway)`: cardinality has absolute
priority; at a fixed cardinality minimise global fixed-doorway topological mean depth. No
weighted sum, no angular criterion.

## Motivation (Hill 40 finding)
Deletion minimality established before topological optimisation is **not retained** after
one-for-one exchanges. The historical Hill 40 optimised 32-line map contained four deletable
lines (1400, 1417, 1439, 1486); removing them yields a certified 28-line map. The revised
optimiser therefore re-establishes cardinality minimality (deletion + two-for-one) after every
accepted topological exchange.

## Frozen F1–F5 predicates (unchanged)
- F1 convex-region coverage (exact positive-interior).
- F2 doorway coverage (boundary-robust positive-interior incidence).
- F3 one connected embedded network.
- F4 exact GF(2) winding rank == required (not an approximate cycle count).
- F5 exact physical clearance.
`certifier.evaluate` is the authoritative final arbiter; the optimiser calls it for every
accepted transformation and for the returned map.

## Algorithm (`canonical_lexicographic_optimizer.LexicographicOptimizer`)
1. **Cardinality closure of the start** — complete single-line deletion (restart after each
   acceptance), then deterministic restricted two-for-one `S−{a,b}+{c}` (candidate `c` must
   cover all regions uniquely covered by a or b — a conservative necessary F1 condition),
   alternating with re-deletion until stationary. Statuses: deletion-complete,
   two-for-one-complete, two-for-one-budget-limited.
2. **One-for-one depth pass** — complete pass over the full neighbourhood `S−{a}+{c}`
   (deterministic order: descending line length then id). Accept the single best strictly
   depth-improving feasible exchange (tolerance 1e-12).
3. **Immediately after each accepted one-for-one exchange**, run cardinality closure again.
   - If cardinality decreases: the smaller map is accepted regardless of depth
     (lexicographic), statistics recalculated, depth optimisation restarts at the new
     cardinality.
   - If cardinality is unchanged: continue depth optimisation.
4. **Invariant**: before reporting a checkpoint, deletion minimality is re-verified. A state
   with an obvious deletion is never reported as a completed canonical map.
5. **Stopping**: a complete pass with no improvement; a declared budget reached; or a
   cardinality decrease triggering a restart. The termination reason is recorded.

## Budget accounting (§11)
A single `SearchStats` object tracks: transformations enumerated, fast feasibility
evaluations, full feasibility evaluations, topology evaluations, accepted exchanges, passes
completed, budget-exhausted flag, termination reason, cardinally-closure restarts (with an
explicit restart log), accepted deletions/two-for-one/one-for-one. There is no hidden
nested-loop cap. Unlike the frozen `hill40_restoration.stage_b` (`while tested < 20000`
independent of the declared budget) and the frozen `terrain_run.stage_b` (restarts after each
acceptance so its budget is a trial count, not a guaranteed complete pass), this module uses
explicit complete-pass semantics and reports partial vs complete honestly.

## Fast feasibility (§13)
Exact incidence matrices (region/door), exact clearance, CSR adjacency, exact winding rank.
The fast prefilter rejects only on violations of necessary conditions, so it can never
reject a valid candidate. A fast-True is always confirmed by `certifier.evaluate`. Validated
against the certifier on the references and constructed/real trials (no false rejections).

## Cycling prevention (§12)
State fingerprint = SHA-256 of the sorted selection; a visited-state register records every
accepted state. Same-cardinality exchanges require strict depth decrease; cardinality
reductions require strict cardinality decrease; every accepted step strictly improves the
lexicographic objective. A strict (non-escaping) implementation never accepts a non-improving
transition.

## Cardinality escape (§10)
The optional depth-worsening escape (a one-for-one that enables a reduction) is available as
a separate experimental mode (Hill 40 `hill40-cardinality-topology-alternation-1`) and is not
the default. The default optimiser only accepts depth-improving one-for-one exchanges, each
followed by closure.

## Reusability (§7)
The module is terrain-agnostic: it takes any problem exposing the canonical attributes, the
fingerprint pair, the certifier and the topology evaluator. It returns the best-found
selection, certificate, cardinality, doorway depth, full accepted-move history, statistics,
local-optimality status and algorithm version.

## Honest optimality
`best_found: true`, `globally_optimal: false`. No global cardinality lower bound is claimed.
