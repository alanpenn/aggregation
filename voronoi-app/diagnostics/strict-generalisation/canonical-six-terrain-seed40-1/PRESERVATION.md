# Preservation checkpoint — canonical six-terrain seed-40 study

Preserved 2026-12-13. This directory records the completed canonical axial-map study for all
six seed-40 terrains (Flat, Hill, Ridge, Shoulder, Converging Valleys, Twin Peaks). It is a
preservation snapshot, not a new experiment: no geometry, selection or certification was
regenerated during preservation — only verification and manifesting.

## Three research stages (kept strictly separate)

**A. Canonical geometric construction** — exact `proved_global` maximal convex spaces, the
admissible exact maximal axial candidate pool, and the complete F1–F5 constraint set
(coverage, doorway, connectivity, independent circulation rings via GF(2) winding rank,
building clearance).

**B. Canonical topological optimisation** — best-found minimum-cardinality F1–F5-valid line
selection, followed by same-cardinality global topological mean-depth minimisation over all
4,950 fixed-doorway pairs.

**C. Subsequent angular enrichment** — a separate downstream stage that may *add* lines to a
canonical map to improve angular efficiency. It is **not** part of the saved canonical
minimum-line construction. Angular-enriched selections must never be mixed into these frozen
canonical selected-line sets.

## Frozen references

- `canonical-seed40-reference-manifest.json` — full per-terrain fingerprint/hash manifest.
- `canonical-seed40-frozen-references.json` — immutable-by-convention register of the compact
  and topologically optimised selected candidate IDs.

Compact maps are **best-found**, not generally certified global minima. Flat 40 retains the
established bound `19 ≤ N* ≤ 28`; the other terrains have no proven global lower bound.

Any future change to the exact maximal-region generator, candidate pool, F1–F5 predicates or
selector must create a **new versioned reference** rather than overwrite these identities.

## Large data — external (iCloud archive)

The exact maximal-region datasets and checkpointed cover `work/` trees (~329 MB) are not in Git.
They live in the iCloud snapshot:

`~/Library/Mobile Documents/com~apple~CloudDocs/ResearchArchives/aggregation-data/strict-generalisation/canonical-six-terrain-seed40-2026-12-12/`

Each manifest entry records the exact relative path and SHA-256 of the region dataset
(`<terrain>/work/cover/<key>/cover.json`). Flat 40's exact regions are in Git
(`research/flat40/maximal-regions.json`).

## Reproduction (read-only verification)

```
.venv/bin/python -m pytest diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/tests -q
.venv/bin/python diagnostics/strict-generalisation/canonical-six-terrain-seed40-1/scripts/replay_verify.py
```

Expected: 15/15 experiment tests pass; replay `ALL REPLAY OK`; Flat 40 and Hill 40 reference
hashes unchanged. Exact-cover regeneration and optimisation are not required to verify the
frozen references — only the saved certificates and the archived cover datasets.
