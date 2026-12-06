# Research handover — validated Flat 40 doorway access and angular routing

Checkpoint before angular-map optimisation. This document is tracked in Git; the full
experimental outputs and datasets live under `voronoi-app/diagnostics/` which is **git-ignored**
(`.gitignore`: `voronoi-app/diagnostics/`) and is preserved in the iCloud recovery archive (see the
checkpoint report). Nothing here reruns calculations; it records the validated state.

## Frozen benchmark
Corrected Flat 40 settlement: 100 doorways, 1,534 maximal axial candidates, 596 maximal convex
regions; certified 28-line and 31-line maps. Frozen geometry fingerprint (sha256 of exact door points,
candidate endpoints, building polygon coords):
`23010f06a6fc5a9291fee2187d0bbc69f3c01a5f28b24d990fc77ca8e94ca9dd`.

## Completed experiments (all under `voronoi-app/diagnostics/strict-generalisation/`)
| Directory | Purpose |
|---|---|
| `angular-occlusion-events-1/` | Occlusion-ray event method; d1/c1080 regression |
| `angular-occlusion-audit-1/` | 470-pair stratified visibility audit (428 match, 42 chaotic) |
| `angular-chaotic-diagnosis-1/` | Classified 42 chaotic → 37 boundary artefacts + 5 doorway-on-candidate |
| `angular-five-case-visualisation-1/`, `angular-five-case-geometry-check-1/` | Doorway placement/face-hugging verification |
| `angular-doorway-on-line-1/` | Exact 1-D doorway-on-candidate access |
| `angular-full-access-exact-1/` | **Complete 153,400-pair doorway–candidate access dataset** |
| `angular-full-network-validated-1/` | Provisional whole-line angular matrices (superseded) |
| `angular-attachment-corrected-1/` | Corrected finite-event attachment; six matrices |
| `angular-final-validation-1/` | Final precision fix + standardised statistics (current reference) |

## Validated algorithms
- **Doorway access** (`angular-full-access-exact-1/access_engine.py`, `run_full_access.py`):
  exact-rational 1-D method for door-on-candidate; occlusion-ray events + robust interior-penetration
  classifier (buildings shrunk 1e-7, validated 0-mismatch vs exact on 350 samples) for off-candidate.
  Dataset: 153,400 records, 100 doors, 1,534 candidates, **0 unresolved/errors**.
- **Angular routing** (`angular-attachment-corrected-1/graph.py`, and exact `angular-final-validation-1/graph.py`):
  directed states (line,event,sign); forward=0, reversal=180, transfer=directed parent angle;
  doorway attaches only at events inside a stored visible interval, terminal angle at that exact
  point (full-precision door-on-candidate td). Dijkstra per origin.

## Current reference angular-depth results (means over 4,950 unordered doorway pairs)
| Network | Configurational mean | Complete mean |
|---|---:|---:|
| Full network (1,534) | 12.486° | 110.037° |
| 28-line map | 33.898° | 142.138° |
| 31-line map | 28.211° | 137.478° |

Matrices: `angular-final-validation-1/matrices/{full,map28,map31}_{config,complete}.npy`.

## Validation status
- Config symmetry exact (~6.4e-14); monotonicity full ≤ reduced: **0 violations** both metrics/maps.
- **Known numerical issue (not fixed, disclosed):** complete-metric reversal asymmetry ≈ 1.7e-6°
  confined to doorway 32 — a near-tie among multiple admissible attachments (see
  `angular-final-validation-1/door32-precision-diagnosis.md`); not a rounding bug; not symmetrised.

## Reproduce
Uses the existing Python 3.12 environment. Full-access run and angular runs are documented in each
directory's README/method. The access dataset must not be regenerated; it is preserved in the iCloud
archive and in `diagnostics/`.
