# Method

Completes the Flat 40 topological measurements missing from the frozen 30-case dataset and
seeks an improved 28-line selection via the SAME fixed-cardinality procedure used for the other
canonical cases. Does not alter the frozen 28-line map or its certificate.

## Inputs (verified against the frozen seed-40 manifest)
- HEAD = frozen commit `30cb6c4`; 0 tracked changes on entry.
- Exact Flat 40 regions `research/flat40/maximal-regions.json` SHA-256 `b0eb7f7a…` matches the
  manifest; candidate-pool fingerprint `78eb65a1…`; 596 regions, 1,534 candidates, 100 doors,
  required rank 24. Frozen 28-line certificate SHA matches the manifest (`input-verification.json`).
- Nothing regenerated; settlement and convex regions untouched.

## Step 1 — baseline topology (`run_completion.py`)
`canonical_core_restored.canonical_flat40_problem` rebuilds the exact F1–F5 problem with the
established doorway incidence (`cand_doors`, exact-ring `halfplanes`) and chosen-graph. The
frozen 28-line selection `REF28` is re-certified with `certifier.evaluate` (F1–F5, rank 24/24)
and measured with `topological_eval` over all 4,950 unordered doorway pairs (door attaches at
zero cost to any selected line with positive-interior incidence). Internal axial mean depth,
mean degree, diameter, max/zero-proportion depths and the full distribution are recorded.

## Step 2 — fixed-cardinality optimisation
The frozen seed-40 `terrain_run.stage_b` (bounded one-for-one exchanges, budget 80,000) is run
verbatim on `REF28`; every accepted exchange re-checks F3/F4/rank via the fast gate and the
full `certifier.evaluate` for improvements. Cardinality is asserted == 28 throughout. A bounded
same-cardinality two-for-two pass (80,000) is then attempted from the one-for-one optimum; it
accepted none, so the result is locally stationary under the tested neighbourhood.

## Step 3 — independent replay
The problem is rebuilt from scratch, the saved selection reloaded, and re-certified; fingerprints
must match, cardinality must be 28, and the mean depth must reproduce to 1e-12.

## Step 4 — derived dataset
`build_dataset.py` copies `canonical-multiseed-30-1/master-results.csv`, fills ONLY the flat-40
topology columns, and asserts the other 29 rows are byte-identical. The original master CSV,
the frozen seed-40 manifest and certificate are not modified.

No angular metric is computed anywhere. No commit or push.
