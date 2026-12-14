# Report — 30-configuration canonical multi-seed replication

Replicated the frozen canonical axial-map pipeline across six terrains × four seeds (7, 42,
101, 202). All 24 new cases are complete and fully F1–F5 certified; combined with the six
frozen seed-40 references this is a 30-case dataset. No algorithm change, no angular
influence, nothing committed. HEAD = frozen commit `30cb6c4`.

## Baseline and compatibility
The archive holds frozen records only for seeds 40–45. The frozen generator, driven from the
seed-parameterised configuration, reproduces archived seed-42 settlement, topology and exact
candidate pool **byte-identically** (flat/ridge/converging_valleys; `reproduction-compatibility.json`).
Seeds 7/101/202 were therefore generated reproducibly with the frozen algorithm and their
provenance recorded per case (`regenerated-from-frozen-config`); seed 42 uses frozen records.

## Results (24 new; min–max over seeds)
| Terrain | Regions | Candidates | Rank | Compact lines | Optimised MD | Improvement % |
|---|---:|---:|---:|---:|---:|---:|
| Flat | 521–594 | 1433–1592 | 17–26 | 24–36 | 0.861–1.419 | 7.4–14.1 |
| Hill | 629–694 | 1429–1535 | 15–19 | 30–37 | 0.877–1.504 | 10.5–22.8 |
| Ridge | 515–550 | 1436–1596 | 1–6 | 16–23 | 1.028–2.054 | 10.3–41.1 |
| Shoulder | 448–678 | 1176–1640 | 4–16 | 17–28 | 0.885–1.267 | 9.6–23.7 |
| Conv. Valleys | 354–605 | 1048–1549 | 3–7 | 10–20 | 0.468–1.075 | 2.4–13.1 |
| Twin Peaks | 591–680 | 1422–1615 | 13–16 | 25–28 | 0.681–0.956 | 6.3–24.8 |

Mean lines/region 0.042 (range 0.024–0.066); mean topological improvement **15.1%** (range 2.4–41.1%).
Full per-case values: `master-results.csv`; terrain×seed matrices: `matrix_*.csv`.

## Answers to §1 objectives
1. **Maximal convex spaces** vary strongly with both terrain and seed — e.g. converging valleys
   354–605 vs hill 629–694 — confirming substantial realisation-specific variation, not just a
   terrain effect.
2. **Candidate pools** are 1048–1640, tracking region counts.
3. **Required lines** correlate with required circulation rank, which ranges 1–26 (ridge seed 202
   rank 1 → 16 lines; shoulder seed 202 rank 16 → 28 lines). Rank is the dominant constraint.
4. **Independent circulation rings** (F4) remain the binding constraint throughout; the F4
   ring-closure repair was needed on 5 cases (one missing ring each).
5. **Topological mean depth** (optimised) spans 0.468 (cvv seed 42) to 2.054 (ridge seed 42).
6. **Same-cardinality improvement** is consistently positive, mean 15.1%; largest where the
   compact seed map had most redundancy (ridge 202: 41%).

## Failure modes and repairs (transparency)
Five first-pass selections were infeasible on exactly one constraint:
- F4 (missing ring): hill-7, hill-101, ridge-42, twin_peaks-101 — closed by adding the smallest
  single/pair (searched over rank-raising candidates) then deleting redundancy.
- F3 (two components): shoulder-101 — bridged by the shortest path in the candidate graph.

These are search-completeness repairs to the *selector*, not semantic changes; F1–F5 meanings
are unchanged and every final map is certified by the unmodified `certifier.evaluate`. All five
were re-run and now pass full F1–F5 and replay.

## Hypotheses (not proven; single realisation per seed, chosen reference seeds)
- Terrain morphology shapes convex-region counts and required rank systematically (e.g. converging
  valleys fewest regions/lowest rank; hill/twin peaks highest).
- Required rank is a stronger determinant of line count than region count.
These are consistent with the data but confounded by seed; a statistical terrain-effect study
needs more seeds and is not attempted here.

## Optimality
All counts are **best-found** (deletion-minimal, bounded two-for-one). No global lower bounds
except Flat 40's 19 ≤ N* ≤ 28.

## Reproducibility
24/24 replays certify with matching fingerprints; 26/26 multi-seed tests pass; the frozen
seed-40 suite (15/15) and all frozen references are unchanged; 0 git tracked changes.
