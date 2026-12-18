# Report — Hill 40 cardinality/topology alternation

## Executive summary

| Method | Starting lines | Final lines | Final doorway MD | F1–F5 | Search status |
|---|---:|---:|---:|---|---|
| Original compact map | 32 | 32 | 1.2168 | PASS | Historical |
| Original topological map | 32 | 32 | 1.1214 | PASS | Historical |
| A – Direct reduction | 32 | **28** | 1.1572 | PASS | deletion-complete; two-for-one-complete (121,403 trials, 0 accepted) |
| B – Alternating | 32 | **28** | 1.1521 | PASS | depth-opt stationary at 28 |
| C – Cardinality escape | 32 | 28 | 1.1521 | PASS | 308 feasible 1-for-1 neighbours; deletion-complete (0 escapes), two-for-one bounded (924,000 trials, 0 escapes) |
| three-for-two diagnostic | 28 | 28 | – | PASS(core) | priority-ordered, budget-limited (204/3276 triples complete, 0 accepted) |

## Principal finding

The historical **topologically optimised 32-line Hill 40 map was not deletion-minimal.** Lines
**1400, 1417, 1439, 1486** can each be removed while preserving full F1–F5 and the exact
winding rank 17, producing a certified **28-line map** (a strict cardinality reduction of 4).
The stored `deletion_minimal: True` referred to the compact stage-A map; deletion was never
tested on the optimised map in the original run.

The 28-line map is:
- **deletion-minimal**: no single remaining line can be removed (verified, all 28 tested);
- **two-for-one irreducible** under a *complete* restricted two-for-one enumeration (121,403
  trials, no budget exhaustion) and a 200,000-trial unrestricted sample;
- **locally stationary under one-for-one depth optimisation**: complete passes accept no
  improvement after convergence.

Doorway mean depth at 28 lines is **1.1521** (vs 1.1214 at 32). Depth worsens because the map
is smaller; under the lexicographic objective (lines first) the 28-line map is preferred.

## Final analysis (explicit answers)

1. **Deletion-minimal (original 32)?** No. Four lines (1400,1417,1439,1486) are deletable → 28.
2. **Two-for-one irreducible?** The 28-line core is irreducible under a *complete* restricted
   two-for-one enumeration. The 32-line map's two-for-one neighbourhood was not exhaustively
   searched (deletion dominates first); the bounded samples found nothing.
3. **Alternating < 32?** Yes — 28 lines (from the initial deletion).
4. **Depth-worsening one-for-one unlocks a reduction?** No evidence: 308 feasible one-for-one
   neighbours of the 28-core yielded 0 deletion escapes (complete) and 0 two-for-one escapes
   (bounded).
5. **Escape vs ordinary two-for-one?** No advantage observed; the 28-line result is already
   reached by plain deletion, and no escape reduced below 28.
6. **Rank 17 preserved?** Yes in all accepted maps (measured = required = 17).
7. **Depth vs 1.1214?** 1.1521 at 28 lines — worse, as expected for a genuine line reduction.
8. **Effort.** Two-for-one complete: ~97 s / 121,403 trials. Depth one-for-one full sweep:
   ~26 s / 40,992 trials. C: ~16 min (308 neighbours + 924,000 escape trials). Three-for-two:
   ~39 s / 6,000,000 trials (budget-limited).
9. **Generality.** The single cheap step — *test deletion on the optimised map* — produced the
   entire 32→28 gain here at negligible cost and is directly applicable to the other 29 canonical
   cases as a post-optimisation cleanup.
10. **Unproven.** Global cardinality minimality (no lower bound). Three-for-two irreducibility
    (diagnostic budget-limited). Two-for-one irreducibility of the 32-line map (not exhaustively
    tested). Whether some three-for-one / higher-order move reaches < 28 lines.

## Verification
- Both frozen references re-certified (F1–F5, rank 17, 4,950/4,950 doorway pairs reachable).
- Frozen reference hashes unchanged: `hill40-selection-results.json`
  `85db1c16…`, `hill40-topological-results.json` `aa7868fe…`.
- Every saved final map independently reloaded from a fresh problem build and re-certified;
  fingerprints match (`replay-verification.json`).
- Fast prefilter validated against the full certifier (no false rejections/admissions).
- Tests: 10/10 pass. Canonical regression (axial restoration): 12/12 pass.

## Figures
Exact maximal-convex-space coverage overlays (frozen exact cover, not the approximate cover):
- `figures/01_exact_regions_compact32.png` — 592 exact convex spaces + compact 32.
- `figures/02_exact_regions_topological32.png` — + optimised 32.
- `figures/04_accepted_reductions.png` — deleted lines in red (1400,1417,1439,1486), kept black.
- `figures/05_final_best_found_28.png` — final 28-line map + exact coverage.
- `figures/06_before_after_connectivity.png` — connectivity before/after.
- `figures/07_doorway_depth_distributions.png`, `figures/08_sequence_lines_and_md.png`.

## Integrity statement
No production code, frozen geometry, exact cover, reference selection, certificate or iCloud
archive was modified. Nothing was committed or pushed.
