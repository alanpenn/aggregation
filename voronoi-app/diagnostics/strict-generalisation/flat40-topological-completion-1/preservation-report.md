# Preservation report — Flat 40 topological completion and 30-case analytical dataset

Date: 2026-12-14
Branch: `shortest-path-tangent-backbone`
Repository: `https://github.com/alanpenn/aggregation`

## Scientific integrity

- Historical Flat 40 reference (frozen 28-line map and certificate) is byte-identical to the
  frozen baseline. Verified: exact regions `b0eb7f7a…` (596 regions), frozen 28-line certificate
  `7b51e892…`, seed-40 `synthesis.json` `97d8282d…`, 30-case `master-results.csv` `8a1d57c7…`
  — all four confirmed at full SHA-256 precision against the frozen manifests.
- New 28-line topologically optimised map independently re-certifies F1–F5, measures winding
  rank 24 (required 24), and replays exactly (`replay_ok: true`).
- Fixed-doorway mean depth 1.0696969697 → 1.0236363636 over all 4,950 unordered pairs.
  Recalculated improvement using unrounded values: `100 × (1.0696969697 − 1.0236363636) /
  1.0696969697 = 4.3059 %` (≈ 4.31 %).
- 12 accepted one-for-one exchanges, 11 distinct selected-line identities changed; bounded
  two-for-two pass accepted 0. Status: **best-found, locally stationary under the tested
  neighbourhoods; NOT globally optimal.** Cardinality optimality unproven; historical bound
  `19 ≤ N* ≤ 28` retained.
- All 30 configurations now carry complete topological measurements in the completed dataset.
- Combined (recomputed from `canonical-30-completed-topology.csv`): n = 30; mean optimised
  doorway depth 1.030421 (range 0.468210–2.053737); mean topological improvement 14.673 % over
  the 25 cases with a defined improvement (the other 5 are seed-40 cases where compact and
  optimised selections coincide, so improvement is 0/0 and undefined).

## GitHub

- Repository: `https://github.com/alanpenn/aggregation`
- Branch: `shortest-path-tangent-backbone`
- Parent commit (frozen baseline): `30cb6c4e9546566005505502f6e9b53ab374ca1f`
- Commits pushed:
  - `c929b08` — Preserve 30-case canonical multiseed study lightweight artifacts (128 files).
  - `46d2042` — Preserve Flat 40 topological completion and 30-case analysis dataset (26 files).
  - `9d57b79` — Correct Flat 40 manifest hash labels (2 files).
- HEAD after push: `9d57b791523683afe154834bc923b05b9469716e` (local == `origin` == `ls-remote`).
- Commit URLs:
  - https://github.com/alanpenn/aggregation/commit/46d2042b00f021f0a560ea66aefb9f882ff12040
  - https://github.com/alanpenn/aggregation/commit/9d57b791523683afe154834bc923b05b9469716e
- Files: Flat 40 supplement 26 (scripts, tests, config, README/method/report, input verification,
  baseline topology, optimised selection, full F1–F5 certificate, exchange history, topological
  comparison, provenance/reference manifests, completed dataset + manifest, 6 figures). 30-case
  lightweight artifacts 128 (summaries, per-case JSONs, figures, scripts, tests).
- Remote verification: fast-forward push, no force-push, no history rewrite of published work.
  `git diff 30cb6c4 9d57b79` over seed-40, exact-region and axial-restoration trees is empty.
- Tests: Flat 40 completion suite **6/6 passed**; seed-40 six-terrain suite **15/15 passed**;
  30-case multiseed suite **26/26 passed** (lightweight, no heavy enumeration rerun).

## iCloud

- Archive path: `~/Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data/strict-generalisation/flat40-topological-completion-2026-12-14/`
- File count: 36; archive size ≈ 179.39 MB.
- Checksum verification: `archive-checksums.sha256` — 36/36 files verified, 0 mismatches,
  0 missing. 27 experiment files and 4 dependency copies byte-identical to repository sources.
- External dependencies: Flat 40 exact regions `b0eb7f7a…` (in repo + seed-40 iCloud archive,
  not duplicated) and parent public commit `30cb6c4` — both resolved and verified.
- Git bundles: incremental `git/flat40-topological-completion.bundle` (thin) and self-contained
  `git/shortest-path-tangent-backbone-full.bundle` — the latter clones cleanly to `9d57b79` with
  all 26 Flat 40 and 128 30-case files (verified via temporary bare clone).
- Cloud synchronisation status: local copy complete and byte-verified; `brctl` currently reports
  `needs-sync-up` / `pending-sync-up` (upload scheduled). **Cloud-upload completion NOT yet
  independently confirmed**; see `cloud-upload-confirmation.json`.

## Data provenance

- Original 30-case dataset: `canonical-multiseed-30-1/master-results.csv`,
  SHA-256 `8a1d57c7738fdc2ecd61ad9ec1ce6e987436c831bf9a84fe008639f1025998c2` (unchanged).
- Completed analytical dataset: `canonical-30-completed-topology.csv` (designation: *Canonical
  30-case completed-topology analytical dataset, version 1*),
  SHA-256 `a1827cbc196317826ceff714541d1bbb18f3cb9c15d9cf28e19e4181e5891f42`.
- Fields changed: only the `flat`/`40` record — `md_before` (`""` → `1.069697`), `md_after`
  (`""` → `1.023636`), `improvement_pct` (`""` → `4.306`); one column `topology_status` added.
- Other 29 records: byte-identical to the original across all original fields (verified by
  full field-by-field comparison; 0 unexpected differences).
- Optimiser: frozen seed-40 `terrain_run.stage_b` one-for-one (budget 80,000) + bounded
  two-for-two (budget 80,000); same protocol as the other canonical cases (no separate version).
- Evaluator: `topological_eval` (fixed-doorway over 4,950 pairs) + `certifier.evaluate`
  `canonical-f1f5-certifier-1.0.0`.

## Outstanding issues

- Cloud upload of the archive is not yet confirmed (`needs-sync-up`). Local copy and byte-level
  verification are complete; re-check with `brctl status | grep flat40-topological-completion-2026-12-14`.
- The 30-case study is preserved via lightweight artifacts (commit `c929b08`) and the
  completed dataset; its ~2 GB per-case cover checkpoints/geometry caches were intentionally not
  committed. This satisfies the "lightweight original 30-case manifests and summaries"
  dependency option. The completed dataset therefore has a resolved, committed source reference.
- Correction note: an earlier attempt to amend the already-pushed preservation commit would
  have rewritten published history and was undone; the manifest hash-label fix was instead
  applied as a forward commit `9d57b79`. No force-push was used.
