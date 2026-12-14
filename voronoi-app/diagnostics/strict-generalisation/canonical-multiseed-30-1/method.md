# Method — 30-configuration multi-seed replication

Replicates the frozen canonical axial-map pipeline across six terrains × four seeds
(7, 42, 101, 202), combined with the frozen seed-40 references to form a 30-case dataset.
This is replication, not algorithm development. Angular metrics are excluded. Nothing is
committed or pushed.

## Baseline and compatibility
Repository `alanpenn/aggregation`, branch `shortest-path-tangent-backbone`, HEAD = frozen
commit `30cb6c4` (tree identical: 0 tracked diffs; `src/` and `experiments/` unchanged). Read
the frozen manifests (`canonical-seed40-reference-manifest.json`, `canonical-seed40-frozen-references.json`,
`dependency-manifest.json`) from the seed-40 iCloud snapshot.

The archive holds frozen settlement/topology/candidate records only for seeds 40–45. For
seeds 7/42/101/202 the frozen **configuration** is seed-parameterised; `scripts/_repro_check.py`
shows that regenerating settlement→topology→exact-candidate-pool from the frozen configuration
reproduces the archived seed-42 records **byte-identically** (flat, ridge, converging_valleys;
see `reproduction-compatibility.json`). Seeds 7/101/202 are therefore generated reproducibly
with the frozen algorithm, recording provenance honestly per case.

## Stage A — exact geometric construction (`scripts/ms_inputs.py`, `ms_cover.py`)
`ms_inputs.resolve` loads frozen records when present, else regenerates from the frozen config.
`ms_cover.run_case` runs the original directed face-extension crawler
(`ExternalCommittedCrawler` + `SessionReplay`, checkpointed per batch) then certifies per region:
independent `Checker.witness`, global maximality facets (`blocked_facets`), exact coverage overlay.
Only `exact_proved_global` is used; approximate `regions_wkb` is never admitted.

## Stage B/C — selection and topology (`scripts/ms_select.py`)
Reuses the frozen seed-40 Stage-A/B search primitives (`terrain_run.py`, imported unchanged):
greedy seed → winding-rank repair → connectivity closure → deletion under exact F1–F5 →
bounded two-for-one → re-deletion; then fixed-cardinality 1-for-1 exchanges minimising
fixed-doorway mean depth over 4,950 pairs. Every accepted map certified with
`certifier.evaluate` (F1–F5). No angular objective.

## Verification (`scripts/ms_batch.py`, `replay_verify` path)
Each saved selection reloaded from disk and re-certified with matching fingerprints. Cases run
one terrain at a time per seed-process (4 concurrent seed-processes; ~0.3 GiB each).

## Controls
- Do not modify frozen seed-40 datasets, certificates or selected IDs.
- Do not alter algorithms or F1–F5 semantics.
- Line counts are **best-found** (deletion-minimal, bounded exchanges); no global lower bounds
  except Flat's 19 ≤ N* ≤ 28.
