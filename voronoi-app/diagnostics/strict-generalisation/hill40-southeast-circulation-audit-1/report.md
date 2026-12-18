# Hill 40 south-eastern circulation audit

Read-only geometric and topological audit of the **final 28-line Hill seed-40 canonical axial
map** (from `canonical-30-lexicographic-reoptimisation-1/results/hill-40.json`). No source code,
frozen reference, selected map or archived data was modified; nothing committed or pushed.

## Verdict

**A. A rendering artefact.** The suspected "non-intersection" of the near-vertical eastern
boundary line and the long near-horizontal southern boundary line does not exist. In exact
arithmetic the two selected segments intersect transversally at an interior point, the pair is
an edge of the candidate intersection graph, and the south-eastern circulation class is
realised by a selected bounded face whose boundary turns at exactly that intersection.

The observation is **not** B or C: there is no gap in the selected lines and no missing
required circulation class. (A minor related remark about the *definition* of required
circulation follows in §3.)

---

## 1. Geometry of the two suspected lines

The two lines identified from the figure:

| role | candidate ID | exact endpoints (float) | length | angle |
|---|---:|---|---:|---:|
| eastern near-vertical boundary | **1490** | (85.91, 82.19) → (98.26, 0.00) | 83.12 | 98.5° |
| southern near-horizontal boundary | **207** | (0.00, 7.99) → (100.00, 11.92) | 100.08 | 2.3° |

Exact endpoints are stored as rationals in the frozen pool (e.g. 1490 start =
`49819033810244573591251937095500528678612163/579931454168296740805501586995983752888320`,
`23832804956106686333198479969056306675599037/289965727084148370402750793497991876444160`;
end `(6123642590632578112179326285569/62320764721021424773164433408, 0)`).

**Intersection test (exact rational arithmetic, no floats):**

- Orientation tests on the four endpoints: `orient(p1,p2,q1)` and `orient(p1,p2,q2)` have
  opposite signs, and `orient(q1,q2,p1)`/`orient(q1,q2,p2)` have opposite signs
  → **proper (transversal) intersection**.
- Parametric exact solve `p + t(p2−p) = q + u(q2−q)`:
  - `t = 0.8566108742…` (strictly 0<t<1)
  - `u = 0.9648849125…` (strictly 0<u<1)
  - intersection point **X = (96.4884912545, 11.7854103076)**, verified exactly (`X` lies on
    both lines with zero exact cross product).
- Both segments lie fully inside the 0–100 domain; no clipping.
- `(1490, 207)` is an **edge of the candidate intersection graph** `P.graph`.
- The selected segment graph is one connected component (115 nodes, 146 edges).

Intersection verdict checklist:
- Intersect? **Yes — proper interior intersection.**
- Touch at an endpoint? **No.**
- Would intersect only if extended? **No — they already intersect inside both segments.**
- Genuinely disjoint? **No.**
- Numerical tolerance / clipping artefact? **No.** The apparent gap in the quick-inspection
  figure is a line-width/overlap rendering effect at the very shallow (2.3°) angle of line 207
  meeting the steep (98.5°) line 1490 at the bottom-right corner; the exact geometry meets.

## 2. South-eastern circulation structure

The south-eastern building group belongs to a single occupied block:

- **block `internal-1`** — 17 cells, kind `buildings`, bounds (44.1, 9.8)–(90.7, 51.4),
  centroid (67.0, 32.1). Buildings **80** (at 88.2, 48.2) and **96** (at 46.9, 12.1) both lie
  in `internal-1`; the intervening group between them is in the same block.
- `internal-1` is a genuine **circulation hole `hole-6`** of the accessible-domain topology
  (area 370.8, `associated_blocks = ["internal-1"]`, `unassociated_internal_blocks = []`). The
  accessible domain really does circulate around this SE group: it is an independent hole in the
  open-cell topology, not a dead end.
- There are 17 internal circulation holes ↔ 17 internal blocks ↔ required rank 17.

## 3. F4 audit

The F4 implementation (`experimental_circulation_topology.evaluate_circulation_lines`, called by
`certifier.evaluate`; required rank `P.required = len(internal_blocks) = 17`):

- Builds bounded faces from the selected lines. For each face, computes which internal blocks
  it encloses (block witness point has winding 1 AND the face covers every cell of the block).
  The **winding vector** of each face is the 0/1 vector over the 17 internal blocks.
- `independent_circulation_rank` = GF(2) rank of those winding vectors; **F4** requires
  `rank == required` (17) and no line crossing occupied space.
- `hole_witnesses` additionally records, per block, whether an enclosing face exists.

**For this map the certificate is complete on all three levels:**
1. **Total GF(2) rank** = 17/17.
2. **Subspace coverage** = full (rank = number of blocks, so winding vectors span GF(2)^17).
3. **Each particular class realised** — every one of the 17 internal blocks has exactly one
   enclosing face (`hole_witnesses[*].winding = 1`), `missing_independent_circulation_classes = 0`,
   `missing_axial_rings = []`, `circulation_constraints_satisfied = True`.

So for this instance the rank-17 certificate does guarantee all three. (In general the rank
criterion alone only guarantees the subspace; the per-block enclosing-face check is reported
separately in `hole_witnesses`/`circulation_constraints_satisfied`, and the certifier's F4
verdict uses the rank + clearance test. Here both agree.)

**Required class for the SE block:** `internal-1` is enclosed by **face 2**, winding vector
`[0,1,0,…,0]`. Face 2's boundary (31 vertices, closed) includes, in order:

- line **206**: (39.92, 25.98) → (45.51, 9.78)
- line **207**: (45.51, 9.78) → **(96.49, 11.79)**
- line **1490**: **(96.49, 11.79)** → (89.89, 55.68)
- then 1342, 1362, 873, 1195, 1037, 828, 1077, 1028, 732 back to the start.

The face-2 corner **(96.49, 11.79) is exactly the 1490 × 207 intersection** — the very corner
suspected of being open. The SE circulation class is realised by a selected cycle that turns at
that intersection.

## 4. Original vs selected networks

Figures (enlarged, annotated; building numbers shown; no line IDs on the map):
- `figures/southeast-audit-overview.png` / `.svg` — left: full 100×100 overview with the SE
  block highlighted; right: close-up of the south-eastern corner (58–100, 0–48).
- Legend: red = line 1490, blue = line 207, green = face-2 boundary (selected cycle enclosing
  the SE block), circle = exact 1490×207 intersection.

The accessible-domain circulation (hole-6 around the SE block) **is represented** by the
selected cycle face 2. A *missing selected axial intersection* is not the same as a *missing
accessible circulation route*: here neither is missing — the intersection exists exactly, and
the route/class is realised.

## 5. Candidate-correction diagnostic (not applied)

Because the circulation route is **not** missing, no correction is needed. For completeness,
the nearest unselected candidates to the corner are 1491 (distance 0.03), 1486 (0.58) and 1487
(2.37). Adding any of them yields a feasible **29-line** map (F1–F5 all pass, rank stays 17 —
no new independent class), i.e. a strictly worse cardinality and no new circulation class. They
are redundant, not corrective. Nothing was accepted or saved.

## 6. Files
- `report.md` (this file), `audit-summary.json`
- `figures/southeast-audit-overview.png`, `figures/southeast-audit-overview.svg`
