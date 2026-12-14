# Canonical 30-case completed-topology analytical dataset, version 1

This directory contains the **preferred derived dataset** for subsequent topological
analysis: `canonical-30-completed-topology.csv`.

## What it is
A versioned analytical dataset combining the frozen 30-case canonical axial-map study
(`canonical-multiseed-30-1/master-results.csv`) with the post-hoc Flat 40 topological
completion (`flat40-topological-completion-1/`). Only the Flat 40 topology fields that were
absent from the original dataset are filled; the other 29 records are byte-identical to the
original.

## Designation
**Canonical 30-case completed-topology analytical dataset, version 1.**

This dataset is *derived*. It is deliberately **not** called a "canonical master". The
unmodified original remains `canonical-multiseed-30-1/master-results.csv` and is not replaced.

## Provenance
- `canonical-30-completed-topology-manifest.json` — machine-readable provenance: original and
  completed dataset hashes, the exact Flat 40 fields added/updated, software versions, and
  verification results.
- `flat40-topological-completion-reference.json` — the Flat 40 supplemental reference,
  distinguishing the **historical canonical 28-line map** (frozen) from the
  **supplementary topologically optimised 28-line map** (new).

## Summary
- Configurations: 30.
- All 30 have valid compact line counts, complete F1–F5 certificates, and initial/optimised
  doorway mean depths.
- Mean optimised fixed-doorway depth: ≈ 1.030 (range 0.468–2.054).
- Mean topological improvement: ≈ 14.67% over the 25 cases with a defined improvement (the
  other five are seed-40 cases where compact and optimised selections coincide, so improvement
  is 0/0 and undefined).

Cardinality optimality of the underlying maps remains unproven (19 ≤ N* ≤ 28 for Flat 40).
