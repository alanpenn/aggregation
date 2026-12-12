# Report — canonical axial-map restoration (Flat 40 & Hill 40)

Read-only w.r.t. production/frozen data; nothing committed. All source changes are confined to
this workspace (`scripts/`, `tests/`); production `src/` and `experiments/` are unmodified.

Scientific result: a single authoritative F1–F5 certification interface now gates every map; Flat 40's
28-line reference is fully reproduced and certified; Hill 40 now has a generated exact proved_global
cover (592 regions) and a fully certified 32-line canonical map, topologically optimised at constant
cardinality. Angular metrics were not used.

## Answers to §22
1. **Is the authoritative Flat 40 result fully reproduced?** Yes. Exact 596 regions, 1,534 candidates
   (pool SHA `78eb65a1…`), 100 doors, required rank 24; the recovered selection is the historical
   28 ids; full F1–F5 certificate passes (596/596 regions, 100/100 doors, rank 24/24).
2. **Has the F2 certification gap been closed?** Yes — a single interface `certifier.evaluate`
   reports F1–F5 separately; a controlled phantom-door map that passes the legacy `canonical_core.certify`
   (F1,F3,F4,F5) is rejected by the full certificate (F2 only). Legacy reader unchanged and tested.
3. **Is the canonical loader protected against approximate substitution?** Yes. Canonical constructors
   require `exact_proved_global`; float `regions_wkb` is tagged non-canonical and refused; a terrain
   without an exact cover raises `CanonicalInputError` (no silent GEOS fallback).
4. **Did an exact Hill 40 cover already exist?** No. Inventory across research/, diagnostics/ and the
   aggregation archive found only the 270-region float cover.
5. **Could the original generator produce and certify it?** Yes — the directed face-extension crawler
   (same lineage as the Flat 40 596-region cover) produced it; verification found 0 unresolved,
   0 non-maximal, no duplicates, no strict subsets, 100% domain coverage.
6. **How many exact maximal convex regions in Hill 40?** 592 (proved_global).
7. **Smallest F1–F5-valid Hill 40 line count found?** 32.
8. **Certified globally minimal, locally minimal or feasible?** Deletion-minimal and the best found via
   bounded two-for-one; **not globally proven**. An honest optimality gap remains (no matching lower bound).
9. **Global topological mean depth?** Fixed-doorway MD_doorway = 1.1214 (4,950 pairs, all reachable);
   internal axial mean depth = 2.5847.
10. **How much can same-cardinality exchanges improve that depth?** From 1.2168 (best-found Stage A map)
    to 1.1214 — −7.8% at 32 lines, every step re-certified F1–F5.
11. **How does it differ from the earlier approximate-cover Hill 40 map?** The earlier map is a
    non-canonical, 270-region float-cover experiment (45 lines) and is not comparable by line count:
    the constraint target differs (exact 592 proved_global regions here). The canonical map is smaller
    (32) because the exact cover is coarser where it matters, and it is the only one certified against
    proved_global maximal regions.
12. **What remains before restoring the other four terrains?** Generate exact proved_global covers for
    ridge, shoulder, converging_valleys and twin_peaks with the same crawler driver, verify them, then
    run Stage A/B. The certification, loader and selection machinery are ready and terrain-generic.

## Recommendation
The restored canonical pipeline is **ready for the full six-terrain experiment** provided each terrain
first receives its verified exact proved_global cover (as done for Hill 40). Minimum-cardinality and
topological-depth results must continue to be reported as best-found unless an independent lower bound
is certified. Angular enrichment remains a separate downstream stage and was not run.

## Figures (`figures/`)
1. `01_flat40_596_maximal_convex_spaces.png`  2. `02_flat40_canonical_28_line_map.png`
3. `03_hill40_approximate_convex_cover.png`  4. `04_hill40_exact_maximal_convex_cover.png`
5. `05_hill40_canonical_compact_map.png`  6. `06_hill40_topologically_optimised_map.png`
7. `07_hill40_line_identity_change.png`  8. `08_hill40_doorway_depth_distribution.png`

Same world extent is used for the Hill 40 approximate/exact/map figures.

## Caveats
- Hill 40 cover generation is CPU-heavy (~4,200 s enumeration + exact overlay); the crawler's DFS
  restart-on-batch-resume (original `Replay` behaviour) adds recomputation but never drops work.
- The exact cover generation produced 592 regions; the overlap maximum is 58 (regions overlap, as the
  proven notion of maximality is containment-driven, not a partition). Coverage is 100%.
