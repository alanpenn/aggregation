# Report — canonical six-terrain seed-40 axial-map study

Extends the restored canonical exact axial-map pipeline to Ridge, Shoulder, Converging Valleys
and Twin Peaks (seed 40), producing a consistent six-terrain reference dataset. Every new map is
built on proved_global maximal convex spaces, certified F1–F5, compact-selected, then
topologically optimised at fixed cardinality. No angular metric influenced any selection. No
production code, frozen data or historical output was changed; nothing was committed.

## Six-terrain synthesis

| Terrain | Exact regions | Candidates | Req. rank | Compact lines | MD before → after | Δ % | Cardinality status |
|---|---:|---:|---:|---:|---:|---:|---|
| Flat | 596 | 1,534 | 24 | 28 | reference | — | certified feasible (19≤N*≤28) |
| Hill | 592 | 1,492 | 17 | 32 | 1.2168 → 1.1214 | 7.8 | best-found; deletion-minimal |
| Ridge | 569 | 1,614 | 12 | 24 | 1.1501 → 1.0428 | 9.3 | best-found; deletion-minimal |
| Shoulder | 587 | 1,562 | 11 | 26 | 1.2255 → 0.9307 | 24.1 | best-found; deletion-minimal |
| Converging Valleys | 548 | 1,273 | 6 | 18 | 0.9857 → 0.8040 | 18.4 | best-found; deletion-minimal |
| Twin Peaks | 559 | 1,469 | 10 | 23 | 0.9489 → 0.7517 | 20.8 | best-found; deletion-minimal |

All four new terrains: 100% domain coverage, 0 unresolved, 0 non-maximal, no duplicates, no
strict subsets; every compact and optimised map passes F1–F5 and replays exactly.

## Answers to §21

1. **Globally maximal convex spaces per terrain.** Ridge 569, Shoulder 587, Converging Valleys
   548, Twin Peaks 559 (all proved_global).
2. **Comparison with old approximate covers.** Approximate: 255 / 265 / 205 / 258. Exact covers
   are ~2.1–2.7× larger — as expected, since the proven notion admits every maximal region
   rather than a 2-atom merge per anchor.
3. **Smallest feasible line count found.** Ridge 24, Shoulder 26, Converging Valleys 18, Twin
   Peaks 23 (all best-found, deletion-minimal).
4. **How strongly does required circulation rank constrain selection?** Strongly. rank/lines:
   Ridge 0.50, Shoulder 0.42, CVV 0.33, Twin 0.43 (Hill 0.53, Flat 0.86). F4 is the binding
   constraint: Stage-A deletion and two-for-one removal are almost entirely blocked by the
   winding-rank requirement, and the rank repair (which frequently needs 2 lines) is what
   drives the final count. Coverage/doorway coverage alone would select far fewer lines.
5. **Same-cardinality topological improvement.** −9.3% (Ridge), −24.1% (Shoulder), −18.4%
   (CVV), −20.8% (Twin Peaks) in fixed-doorway mean depth; Hill −7.8%, Flat −0.7% (28-line
   reference). Larger improvements where the compact seed had more redundancy (Shoulder, Twin).
6. **Most compact canonical representation.** Converging Valleys (18 lines; 0.033 lines/region,
   rank 6) — fewest independent rings and lowest density.
7. **Shallowest / deepest topological network.** Shallowest: Twin Peaks optimised depth 0.7517.
   Deepest: Hill 1.1214 (and Flat ~1.06). Shoulder internal depth is deepest pre-optimisation
   (2.99) but optimises strongly.
8. **Relationship between morphology and structure.** Consistent with a structured hypothesis
   (not a proven law): terrains with higher required rank (more internal building blocks) need
   more lines and end deeper (Hill rank 17 → 32 lines, depth 1.12). CVV (rank 6) is both most
   compact and among the shallowest. Twin Peaks attains the shallowest network with high mean
   degree (5.2) and small diameter (4) — a well-connected lattice. Single seed only; see caveat.
9. **Computational effort.** Exact cover generation dominated: enumeration 1–2.5 h per terrain
   (Ridge ~95 min, Shoulder ~65 min, CVV ~75 min, Twin ~95 min) plus ~1 min exact overlay;
   selection build ~50–66 s; Stage A ~11–15 s; Stage B ~10–15 min per terrain at 80k budget.
   Peak RSS ~0.3–0.47 GB per enumeration; one terrain enumerated at a time.
10. **Independent certification / reproducibility.** All eight new maps (compact + optimised × 4)
    reload from disk and re-certify F1–F5 with matching fingerprints (`replay-verification.json`
    per terrain; `scripts/replay_verify.py` → ALL REPLAY OK). 15/15 experiment tests pass; 12/12
    restoration tests pass before and after.
11. **Remaining optimality gaps.** No global lower bounds certified for any new terrain — line
    counts are best-found (deletion-minimal, locally exchange-minimal under an 80k one-for-one
    budget). True minima are unknown; Flat retains 19≤N*≤28.
12. **Ready for multi-seed replication?** The pipeline is stable and reproducible, and terrains
    are processed one at a time with checkpointing. It is ready to begin multi-seed replication,
    with the caveat that exact-cover enumeration is the dominant cost (~1–2.5 h/terrain) and
    will need scheduling across seeds.

## Confirmed vs hypothesised
- **Confirmed:** region counts, coverage, maximality, F1–F5 feasibility, replayed certification,
  achieved winding ranks, compact/optimised line counts and mean depths, improvement percentages,
  reference Flat/Hill unchanged.
- **Hypothesis (single seed, not proven):** the rank/morphology→compactness/depth relationships
  in Q8. Seed 40 is a chosen reference configuration, not an unbiased sample.

## Angular separation
No R4true screening, angular objective, shortcut or route participation entered selection or
optimisation. Saved angular experiments were untouched. Angular enrichment remains a separate
downstream stage after these canonical starting maps are frozen.

## Caveat on approximate vs canonical line counts
Canonical line counts are not directly comparable to the historical approximate-cover counts
(45/32/23/41): the convex-region constraint sets differ (255/265/205/258 approximate vs 569/587/
548/559 exact). A lower canonical count is not evidence that the selector is better; it reflects
a different — and now provably maximal — feasible region set.

## Outputs
`master-results.csv`, `six-terrain-comparison.csv`, `approximate-vs-canonical.csv`,
`input-inventory.json`, `reference-regression.json`, `performance.json`, `resource-monitor.csv`,
`progress.json`, `experiment-config.json`, per-terrain folders (cover summary, maximality
certificate, selection results, topological results, replay verification, 7 figures each),
synthesis figures in `figures/`, and `tests/test_six_terrain.py`.
