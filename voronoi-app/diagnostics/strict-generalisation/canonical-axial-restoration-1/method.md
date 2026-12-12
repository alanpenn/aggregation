# Method

Read-only w.r.t. production and frozen data. No settlement or candidate regeneration; nothing
committed or pushed. All work lives in this diagnostics workspace.

## 0. Preflight
Confirmed repository root, branch `shortest-path-tangent-backbone`, commit `ddeef46`, and that
the working tree had only untracked experiment dirs (no tracked modifications). Read the
completed audit (`canonical-axial-pipeline-audit-1`) and the visual-inspection, topological-pareto
and angular-multiterrain diagnostics.

## 1. Single authoritative F1–F5 certifier (`scripts/certifier.py`)
Assembles the five verdicts from the existing predicates only (no re-implementation):
- F1 `exact_axial.region_coverage` (positive-length interior crossing),
- F2 `config_aware_core` doorway incidence + `region_incidence_angular.positive_interior`,
- F3 `exact_axial._segment_graph` single component,
- F4 `experimental_circulation_topology.evaluate_circulation_lines` (GF(2) winding rank == required),
- F5 `angular.LineClearance.permits_exact`.
Reports each verdict separately plus settlement/candidate/region/doorway fingerprints, required vs
measured winding rank, settings, and validator version. Legacy `canonical_core.certify` is left
unchanged as the historical reader.

## 2. Region-model identity (`scripts/canonical_core_restored.py`)
Canonical constructors accept only ``exact_proved_global`` (real-space vertex rings + proved
maximality). The float ``regions_wkb`` loader is retained but tagged ``float_anchor_approximate``
and refused by ``_require_exact``. A canonical terrain run with no exact cover raises
``CanonicalInputError`` instead of falling back to GEOS regions.

Doorway incidence uses ``halfplanes(exact_ring)`` for each region. (Rotating each edge by 90° or
reading the float Polygon exterior mis-orients the inward normals and yields zero incident regions
for 15/100 Flat 40 doorways; the exact ring reproduces 100/100, matching config-aware F2.)

## 3. Checkpoint 1 — Flat 40 regression
``scripts/run_flat40_regression.py`` rebuilds the exact-596 problem (596 regions, 1,534 candidates,
100 doors, required rank 24), confirms the frozen pool SHA `78eb65a1…` and that the recovered
28-line selection equals the historical ids, and issues a fresh full certificate
(all F1–F5 True, rank 24/24, 596/596 regions, 100/100 doors). The longest-prefix alphabetical
coverage-only greedy (16 lines) fails F3/F4 — noted, not the established greedy.

## 4. Checkpoint 2 — Hill 40 exact cover
Inventory confirmed no exact proved_global cover exists anywhere (only the 270-region float
``regions_wkb``). Generated the exact cover with the original directed face-extension crawler
(``ExternalCommittedCrawler`` + ``Replay``) in a long-lived session checkpointing every batch
(``scripts/hill40_cover_generate.py``). Result: **592 distinct proved_global regions**, 100% domain
coverage, 0 unresolved, 0 non-maximal, no duplicate or strict-subset regions (``scripts/verify_exact_cover.py``).

## 5. Checkpoint 3 — Selection + topology
``scripts/hill40_restoration.py``:
- Stage A: coverage/doorway greedy → exact rank repair → connectivity closure → deletion under exact
  F1–F5 → bounded two-for-one → re-deletion. Result **32 lines**, deletion-minimal, all F1–F5.
- Stage B: fixed-cardinality 1-for-1 exchanges minimising the fixed-doorway topological mean depth
  (4,950 unordered pairs, established attachment convention), every accepted exchange re-certified
  with the full F1–F5 interface. Result **32 lines**, MD_doorway 1.2168 → 1.1214 (−7.8%).

No angular metric is computed. FEAS fast checks during search use exact primitives with the same
semantics; the final reports call the full ``certifier.evaluate``.
