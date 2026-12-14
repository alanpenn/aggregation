# Report — Flat 40 topological completion

Completes the Flat seed-40 topological measurements missing from the frozen 30-case canonical
dataset and seeks an improved 28-line selection using the same fixed-cardinality procedure.
The frozen 28-line map and its certificate are unchanged. No angular criterion was used.
This report was produced by the experiment run; preservation (commit, push and iCloud archive)
is recorded separately in `preservation-report.md`.

## Verification
HEAD = frozen commit `30cb6c4`; 0 tracked changes. Flat 40 region SHA `b0eb7f7a…`, candidate
pool `78eb65a1…`, 596 regions / 1,534 candidates / 100 doors / rank 24, frozen 28-line
certificate SHA — all match the frozen seed-40 manifest (`input-verification.json`). The frozen
28-line ids reproduce and re-certify F1–F5.

## Baseline vs optimised 28-line map

| Measure | Historical 28-line | Optimised 28-line |
|---|---:|---:|
| Line count | 28 | 28 |
| F1–F5 | Pass | Pass |
| Winding rank | 24 | 24 |
| Doorway mean depth (4,950 pairs) | 1.0697 | 1.0236 |
| Internal axial mean depth | 2.2989 | 2.2963 |
| Mean axial degree | 5.143 | 5.143 |
| Diameter | 5 | 5 |
| Max doorway-pair depth | 4 | 4 |
| Zero-depth pair proportion | 0.297 | 0.314 |

**Improvement (doorway mean depth): 100 × (1.0697 − 1.0236) / 1.0697 = 4.31%.**

## Optimisation
- One-for-one exchanges (`stage_b`, budget 80,000): **12 accepted**, steady descent
  1.0697 → 1.0236. 11 of 28 lines changed.
- Bounded two-for-two pass (80,000) from that optimum: **0 accepted**.
- Local stationarity: the tested one-for-one and bounded two-for-two neighbourhoods yield no
  further improvement. **Best-found, not globally optimal.**

Every accepted map covers all 596 exact regions, all 100 doorways, stays connected, holds
winding rank 24 and passes clearance — certified with the unmodified `certifier.evaluate`.
The final map independently replays from disk with matching fingerprints and reproduced mean
depth (`optimised-certificate.json`: `replay_ok: true`).

## Why the change is small
The frozen 28-line map was already chosen for compactness/feasibility, not topology, but it is
close to topologically optimal: same-line travel dominates (29.7% zero-depth pairs) and mean
degree (5.14) and diameter (5) are unchanged. Topology improvement is therefore limited to a
modest redistribution of 11 lines (4.31%). This contrasts with terrains whose compact seeds
carried more redundancy (up to 41% in the multi-seed study).

## Derived 30-case dataset
`canonical-30-completed-topology.csv` fills ONLY Flat 40 from these measurements; the other 29
cases are asserted byte-identical to `canonical-multiseed-30-1/master-results.csv`
(`flat40-completion-provenance.json`: `other_29_unchanged: true`). The original master CSV, the
frozen seed-40 manifest and certificate are unmodified.

Completed topologies (n = 30): optimised fixed-doorway mean depth mean **1.030** (range
0.468–2.054); before→after improvement mean **14.67%**.

## Disclosure
Flat 40 uses the SAME selector (frozen Stage-B one-for-one + bounded two-for-two) and the SAME
topological evaluator version (`topological_eval` over 4,950 pairs; `certifier.evaluate` F1–F5)
as the other canonical cases — there is no separate selector or evaluator version. Its depths
were simply absent from the frozen reference and are completed here as a post hoc addition.

## Status
Best-found 28-line selection at 1.0236 (F1–F5, rank 24). Remains within the certified bound
19 ≤ N* ≤ 28; this experiment performed NO cardinality reduction.
