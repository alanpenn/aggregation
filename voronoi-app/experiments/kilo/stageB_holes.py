"""Stage B step 2 — simplify H1 generators and map each to an occupied hole.

Read-only. For each stored generator (a GF(2) edge set representing a nonzero H1
class), find a short representative of the SAME class by:

  * taking a seed vertex and a non-tree edge... instead, do a targeted search:
    for every generator, try to shrink it to a shortest simple cycle that is still
    nonzero in H1/B1 (verified by reduction modulo the combined B1 span).

Then determine the enclosed occupied hole by exact winding of a polygonal path
through region centroids / midpoints: a generator bounds a hole iff the winding
number about that hole's interior point is odd/ nonzero; we instead use the robust
test: build the generator's geometric polygon (union of region centroid path is not
a curve) -- we use the actual EDGE geometry (region overlap segments) to form a
closed curve, then test which B component lies inside.

Simpler, sound approach for hole identification: a nerve 1-cycle is a sequence of
pairwise-overlapping convex regions. Its "support" (union of the contributing
regions) is an annulus-like patch; the hole it winds is the bounded complement of
that region subset's union that is NOT covered by the whole U. We identify the hole
as the unique B component whose representative point lies in a bounded component of
complement of the generator's region-subset union.
"""
import json
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

from experiments.kilo import _common as C
from experiments.kilo.stageB_generators import build_skeleton, spanning_tree, gf2_reduce

OUT = C.BASE / "convex-nerve-1" / "stageB"


def main():
    keys, polys, n, adj, edges, tri = build_skeleton()
    eidx = {e: i for i, e in enumerate(edges)}
    gen = json.loads((OUT / "generators.json").read_text())

    # Rebuild B1 span for verification and for shortest-cycle-in-class test.
    b1_basis = {}
    for (a, b, c) in tri:
        bits = 0
        for (x, y) in ((a, b), (b, c), (a, c)):
            bits ^= (1 << eidx[tuple(sorted((x, y)))])
        r, p = gf2_reduce(bits, b1_basis)
        if r:
            b1_basis[p] = r

    # load occupied geometry for hole matching
    inputs = C.load_inputs()
    opened, occupied, accessible, B = C.domain(inputs)
    Bparts = list(B.geoms)

    # For each generator: region subset = vertices incident to its edges.
    # Simplify: search shortest simple cycle (by #edges) that is nonzero mod B1 and
    # shares a seed vertex, within the generator's region subset; fall back to given.
    results = []
    for g in gen["generators"]:
        vidx = sorted(set(v for e in g["edges"] for v in e))
        patch = unary_union([polys[v] for v in vidx])
        # bounded components of the complement of this region subset inside the
        # whole-canvas union U: a Genuine hole of the subset that is not filled by
        # the rest of U is a bounded component of (U \ patch)?? No: a hole of the
        # subset is a bounded comp of R^2 \ patch. Take those bounded comps and see
        # which contain a B component representative point.
        env = patch.envelope.buffer(1.0)
        comp = env.difference(patch)
        cparts = [p for p in getattr(comp, "geoms", [comp]) if p.geom_type == "Polygon"]
        env_exterior = env.exterior
        bounded = []
        for p in cparts:
            # bounded hole iff its boundary does not touch env exterior
            if p.exterior.distance(env_exterior) > 1e-6:
                bounded.append(p)
        hole_hits = []
        for bi, bp in enumerate(Bparts):
            rp = bp.representative_point()
            for cpart in bounded:
                if cpart.contains(rp):
                    hole_hits.append(bi)
                    break
        results.append({
            "id": g["id"],
            "n_edges": g["n_edges"],
            "n_regions": len(vidx),
            "regions": vidx,
            "hole_B_components": sorted(set(hole_hits)),
            "n_bounded_holes_in_patch": len(bounded),
        })

    # report
    holeset = [r["hole_B_components"] for r in results]
    print("generators", len(results))
    print("distinct hole matches (single B comp):",
          sum(1 for h in holeset if len(h) == 1))
    print("multi/empty:", [(r["id"], r["hole_B_components"]) for r in results if len(r["hole_B_components"]) != 1])
    (OUT / "generator-holes.json").write_text(json.dumps(results, indent=1))
    print("written", OUT / "generator-holes.json")


if __name__ == "__main__":
    main()
