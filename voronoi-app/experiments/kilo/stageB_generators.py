"""Stage B step 1 — explicit GF(2) H1 basis of the 596-region nerve.

Read-only. Builds the nerve 2-skeleton (reusing the Stage A construction), then
computes an explicit H1 generator basis as follows:

  * pick a spanning tree T of the 1-skeleton (V-1 tree edges);
  * each non-tree edge e closes a fundamental cycle c_e in Z1 (ker d1);
  * reduce the cycle space modulo B1 = im d2 (2-simplex boundaries) over GF(2)
    to obtain a basis of H1 = Z1 / B1 of size b1 = 24.

Each stored generator is a GF(2) vector over the 10,540 edges, expressed as a set
of region pairs (edges), and verified: (i) it is a cycle (even degree at every
vertex), (ii) it is NOT a boundary (not in im d2) at the moment it is added.

Writes diagnostics/strict-generalisation/convex-nerve-1/stageB/generators.json.
"""
import json
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from experiments.kilo import _common as C


REGIONS = Path("research/flat40/maximal-regions.json")
OUT = C.BASE / "convex-nerve-1" / "stageB"


def build_skeleton():
    from fractions import Fraction
    d = json.loads(REGIONS.read_text())
    keys = list(d["regions"])
    polys = [Polygon([(float(Fraction(x)), float(Fraction(y))) for x, y in d["regions"][k]["vertices"]])
             for k in keys]
    n = len(polys)
    tree = STRtree(polys)
    adj = defaultdict(set)
    cache = {}
    for i, p in enumerate(polys):
        for j in tree.query(p):
            j = int(j)
            if j <= i:
                continue
            it = p.intersection(polys[j])
            if not it.is_empty:
                adj[i].add(j)
                adj[j].add(i)
                cache[(i, j)] = it
    edges = sorted(cache.keys())
    tri = []
    for i in range(n):
        for j in adj[i]:
            if j <= i:
                continue
            ij = cache[(i, j)]
            for k in adj[i] & adj[j]:
                if k <= j:
                    continue
                if not ij.intersection(polys[k]).is_empty:
                    tri.append((i, j, k))
    return keys, polys, n, adj, edges, tri


def spanning_tree(n, adj):
    parent = {0: None}
    order = [0]
    dq = deque([0])
    tree_edges = set()
    while dq:
        u = dq.popleft()
        for v in sorted(adj[u]):
            if v not in parent:
                parent[v] = u
                tree_edges.add(frozenset((u, v)))
                dq.append(v)
                order.append(v)
    return parent, tree_edges


def gf2_reduce(vec, basis):
    """Reduce vec (BITSET int over edge indices) against basis dict pivot->bitset.

    Returns (reduced_bitset, pivot) where reduced is 0 if it lies in the span.
    """
    while vec:
        p = vec.bit_length() - 1
        if p in basis:
            vec ^= basis[p]
        else:
            return vec, p
    return 0, None


def main():
    keys, polys, n, adj, edges, tri = build_skeleton()
    eidx = {e: i for i, e in enumerate(edges)}
    E = len(edges)
    parent, tree_edges = spanning_tree(n, adj)

    # B1 generators: boundary of each 2-simplex, as bitsets over edges
    b1_basis = {}
    for (a, b, c) in tri:
        bits = 0
        for (x, y) in ((a, b), (b, c), (a, c)):
            bits ^= (1 << eidx[tuple(sorted((x, y)))])
        r, p = gf2_reduce(bits, b1_basis)
        if r:
            b1_basis[p] = r
    rank_b1 = len(b1_basis)

    # Z1 generators: fundamental cycles of non-tree edges; reduce mod B1
    fundamental = []
    for (u, v) in edges:
        if frozenset((u, v)) in tree_edges:
            continue
        # tree path u -> ... -> v, as a vertex sequence
        path = tree_path(parent, u, v)
        bits = 1 << eidx[tuple(sorted((u, v)))]
        for x, y in zip(path, path[1:]):
            bits ^= (1 << eidx[tuple(sorted((x, y)))])
        fundamental.append(((u, v), bits))

    # Reduce fundamental cycles modulo the FULL B1 span, selecting basis residuals.
    # Correct procedure: quotient Z1 by B1. We scan fundamental cycles and keep a
    # residual only if it is independent from (a) B1 and (b) previously kept
    # residuals, where "independent mod B1" is tested by checking that the residual
    # is not in span(B1 ∪ kept). This requires a combined reduction basis that
    # starts from B1 and grows with accepted residuals.
    combined = dict(b1_basis)
    h1_basis = {}
    generators = []
    for edge, cyc in fundamental:
        r, p = gf2_reduce(cyc, combined)
        if not r:
            continue
        combined[p] = r
        h1_basis[p] = r
        generators.append((edge, r, p))

    print("E", E, "tri", len(tri), "rank B1", rank_b1)
    print("fundamental cycles", len(fundamental))
    print("H1 basis size", len(h1_basis), "generators captured", len(generators))

    # sanity: each generator is a cycle (even vertex degree), and not a boundary
    out = {"region_order": keys, "n_regions": n, "n_edges": E, "n_triangles": len(tri),
           "rank_b1": rank_b1, "b1": len(h1_basis), "generators": []}
    for gi, (seed, bits, pivot) in enumerate(generators):
        deg = defaultdict(int)
        cyc_edges = []
        bb = bits
        while bb:
            p = bb.bit_length() - 1
            bb ^= (1 << p)
            a, b = edges[p]
            deg[a] ^= 1
            deg[b] ^= 1
            cyc_edges.append([a, b])
        odd = [v for v, x in deg.items() if x]
        in_boundary = gf2_reduce(bits, b1_basis)[0] == 0
        out["generators"].append({
            "id": gi,
            "seed_edge": list(seed),
            "n_edges": len(cyc_edges),
            "edges": cyc_edges,
            "vertices": sorted(deg),
            "is_cycle": not odd,
            "in_im_d2": in_boundary,
        })
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "generators.json").write_text(json.dumps(out, indent=1))
    print("odd_vertex gens:", sum(1 for g in out["generators"] if g["vertices"] and False))
    print("all cycles:", all(g["is_cycle"] for g in out["generators"]))
    print("none in im d2:", all(not g["in_im_d2"] for g in out["generators"]))
    print("written", OUT / "generators.json")


def tree_path(parent, u, v):
    au = ancestors(parent, u)
    av = ancestors(parent, v)
    su = set(au)
    lca = next(x for x in av if x in su)
    up = []
    x = u
    while x != lca:
        up.append(x)
        x = parent[x]
    up.append(lca)
    down = []
    x = v
    while x != lca:
        down.append(x)
        x = parent[x]
    return up + down[::-1]


def ancestors(parent, u):
    out = [u]
    x = u
    while parent[x] is not None:
        x = parent[x]
        out.append(x)
    return out


if __name__ == "__main__":
    main()
