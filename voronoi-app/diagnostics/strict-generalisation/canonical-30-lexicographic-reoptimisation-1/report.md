# Report — canonical 30-case lexicographic reoptimisation (Phase II)

Algorithm: canonical-lexicographic-optimizer-1.0.0 (commit 8ca2ef9). Objective: strict lexicographic (lines, doorway mean depth).

## Summary

- Cases processed: 30
- Cases with reduced cardinality: 15
- Total lines removed: 38
- Mean / median percentage line reduction: 4.6282% / 1.3889%
- Max reduction: 5 lines
- Cases with improved / worsened doorway depth: 4 / 12
- Correlation (required rank vs revised lines): 0.844
- Correlation (exact regions vs revised lines): 0.59 (descriptive only, not causal)

All 30 final maps pass F1–F5 and independently replay. For flat-40 the original optimised doorway depth (1.0236363636) comes from the completed Flat 40 supplement (the master dataset had it empty).

## Per-configuration results

| Terrain | Seed | Regions | Candidates | Req rank | Orig opt lines | Revised lines | Δ lines | Orig md | Revised md | Δ md | Del | 2-for-1 | Depth | F1–F5 | Replay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| flat | 7 | 566 | 1455 | 17 | 29 | 26 | 3 | 1.4194 | 1.4954 | +0.0760 | 2 | 1 | 0 | PASS | PASS |
| flat | 40 | 596 | 1534 | 24 | 28 | 28 | 0 | 1.0236 | 1.0236 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| flat | 42 | 594 | 1489 | 26 | 31 | 30 | 1 | 0.8614 | 0.8651 | +0.0036 | 1 | 0 | 1 | PASS | PASS |
| flat | 101 | 547 | 1592 | 20 | 36 | 35 | 1 | 1.0939 | 1.1014 | +0.0075 | 1 | 0 | 2 | PASS | PASS |
| flat | 202 | 521 | 1433 | 18 | 24 | 24 | 0 | 0.9754 | 0.9754 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| hill | 7 | 662 | 1535 | 19 | 37 | 34 | 3 | 1.0634 | 1.0495 | -0.0139 | 3 | 0 | 3 | PASS | PASS |
| hill | 40 | 592 | 1492 | 17 | 32 | 28 | 4 | 1.1214 | 1.1521 | +0.0307 | 4 | 0 | 3 | PASS | PASS |
| hill | 42 | 694 | 1429 | 16 | 30 | 26 | 4 | 1.0529 | 1.0297 | -0.0232 | 1 | 3 | 3 | PASS | PASS |
| hill | 101 | 629 | 1479 | 17 | 33 | 30 | 3 | 0.8768 | 1.0057 | +0.1289 | 3 | 0 | 0 | PASS | PASS |
| hill | 202 | 675 | 1527 | 15 | 32 | 30 | 2 | 1.5040 | 1.5182 | +0.0141 | 0 | 2 | 2 | PASS | PASS |
| ridge | 7 | 550 | 1563 | 6 | 23 | 23 | 0 | 1.5139 | 1.5139 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| ridge | 40 | 569 | 1614 | 12 | 24 | 24 | 0 | 1.0428 | 1.0428 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| ridge | 42 | 527 | 1536 | 3 | 23 | 22 | 1 | 2.0537 | 2.0693 | +0.0156 | 1 | 0 | 1 | PASS | PASS |
| ridge | 101 | 539 | 1596 | 3 | 20 | 19 | 1 | 1.0279 | 1.0279 | +0.0000 | 0 | 1 | 0 | PASS | PASS |
| ridge | 202 | 515 | 1436 | 1 | 16 | 16 | 0 | 1.2453 | 1.2453 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| shoulder | 7 | 523 | 1467 | 4 | 21 | 21 | 0 | 1.2673 | 1.2673 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| shoulder | 40 | 587 | 1562 | 11 | 26 | 21 | 5 | 0.9307 | 0.9776 | +0.0469 | 1 | 4 | 1 | PASS | PASS |
| shoulder | 42 | 448 | 1176 | 4 | 17 | 17 | 0 | 0.9081 | 0.9081 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| shoulder | 101 | 678 | 1601 | 4 | 17 | 17 | 0 | 1.0628 | 1.0628 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| shoulder | 202 | 642 | 1640 | 16 | 28 | 28 | 0 | 0.8851 | 0.8848 | -0.0002 | 0 | 0 | 1 | PASS | PASS |
| converging_valleys | 7 | 605 | 1462 | 7 | 20 | 20 | 0 | 1.0749 | 1.0556 | -0.0194 | 0 | 0 | 1 | PASS | PASS |
| converging_valleys | 40 | 548 | 1273 | 6 | 18 | 17 | 1 | 0.8040 | 0.8905 | +0.0865 | 1 | 0 | 0 | PASS | PASS |
| converging_valleys | 42 | 578 | 1549 | 5 | 20 | 17 | 3 | 0.7287 | 0.7671 | +0.0384 | 2 | 1 | 1 | PASS | PASS |
| converging_valleys | 101 | 354 | 1048 | 3 | 10 | 10 | 0 | 0.4682 | 0.4682 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| converging_valleys | 202 | 541 | 1413 | 4 | 13 | 13 | 0 | 0.9051 | 0.9051 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| twin_peaks | 7 | 617 | 1615 | 13 | 28 | 28 | 0 | 0.9560 | 0.9560 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| twin_peaks | 40 | 559 | 1469 | 10 | 23 | 21 | 2 | 0.7517 | 0.8515 | +0.0998 | 1 | 1 | 0 | PASS | PASS |
| twin_peaks | 42 | 591 | 1482 | 14 | 26 | 22 | 4 | 0.6810 | 0.8129 | +0.1319 | 3 | 1 | 2 | PASS | PASS |
| twin_peaks | 101 | 680 | 1497 | 16 | 26 | 26 | 0 | 0.8594 | 0.8594 | +0.0000 | 0 | 0 | 0 | PASS | PASS |
| twin_peaks | 202 | 617 | 1422 | 14 | 25 | 25 | 0 | 0.7537 | 0.7537 | +0.0000 | 0 | 0 | 0 | PASS | PASS |

## Provenance

- Original 30-case dataset unchanged: `master-results.csv` SHA-256 `8a1d57c7738fdc2e…`.
- Every case starts from its best preserved optimised map; nothing regenerated.
- Full-precision per-case data in `results/<terrain>-<seed>.json`.
